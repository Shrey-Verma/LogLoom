import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.code_diffs.models import CodeDiffFile, PullRequestDiff
from app.connections.providers.github.app_connection import GithubAppConnection

logger = logging.getLogger(__name__)


class CodeDiffOptimizer:
    """Optimization utilities for code diff operations."""

    def __init__(self, max_workers: int = 5) -> None:
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)

    def get_diffs_concurrently(
        self,
        owner: str,
        repo: str,
        pr_numbers: list[int],
        github_connection: GithubAppConnection,
    ) -> list[PullRequestDiff]:
        """Get multiple PR diffs concurrently for better performance."""
        diffs = []
        validation_errors = []

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_pr = {
                executor.submit(
                    self._get_pr_diff_sync, owner, repo, pr_number, github_connection
                ): pr_number
                for pr_number in pr_numbers
            }

            # Process completed tasks
            for future in as_completed(future_to_pr):
                try:
                    result = future.result()
                    if isinstance(result, PullRequestDiff):
                        diffs.append(result)
                except Exception as e:
                    pr_number = future_to_pr[future]
                    error_msg = f"Error getting PR #{pr_number} diff: {e}"
                    validation_errors.append(error_msg)
                    logger.warning(error_msg)

        if validation_errors:
            logger.warning(
                "Errors processing %s PRs: %s", len(validation_errors), validation_errors
            )

        return diffs

    def _get_pr_diff_sync(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        github_connection: GithubAppConnection,
    ) -> PullRequestDiff:
        """Get PR diff synchronously for thread pool execution."""
        # Get PR details
        pr_details = github_connection.get_pull_request(owner, repo, pr_number)

        # Get PR files
        files_data = github_connection.get_pull_request_files(owner, repo, pr_number)

        files = []
        for file_data in files_data:
            try:
                file = CodeDiffFile.model_validate(file_data)
                files.append(file)
            except Exception as e:
                logger.warning(
                    "Error validating file %s: %s", file_data.get("filename", "unknown"), e
                )
                continue

        # Create PullRequestDiff
        return PullRequestDiff(
            pr_number=pr_details.number,
            pr_title=pr_details.title,
            pr_state=pr_details.state,
            pr_created_at=pr_details.created_at,
            pr_updated_at=pr_details.updated_at,
            pr_merged_at=pr_details.merged_at,
            pr_author=pr_details.author,
            pr_html_url=pr_details.html_url,
            total_files_changed=pr_details.changed_files,
            total_additions=pr_details.additions,
            total_deletions=pr_details.deletions,
            files=files,
        )

    def __del__(self) -> None:
        """Cleanup thread pool executor."""
        if hasattr(self, "executor"):
            self.executor.shutdown(wait=True)
