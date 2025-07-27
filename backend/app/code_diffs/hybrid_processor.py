import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from pydantic import ValidationError

from app.code_diffs.models import CodeDiffFile
from app.connections.providers.github.app_connection import GithubAppConnection

logger = logging.getLogger(__name__)


class HybridCodeDiffProcessor:
    """Hybrid processor that adapts based on file count."""

    def __init__(
        self, small_pr_threshold: int = 50, chunk_size: int = 10, max_workers: int = 8
    ) -> None:
        self.small_pr_threshold = small_pr_threshold
        self.chunk_size = chunk_size
        self.max_workers = max_workers

    def process_pull_request_files(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        github_connection: GithubAppConnection,
    ) -> list[CodeDiffFile]:
        """Process PR files using hybrid approach based on file count."""
        try:
            files_data = github_connection.get_pull_request_files(owner, repo, pr_number)

            logger.info("Processing PR #%s with %s files", pr_number, len(files_data))

            if len(files_data) <= self.small_pr_threshold:
                logger.info(
                    "Using fast processing for PR #%s (%s files)",
                    pr_number,
                    len(files_data),
                )
                return self._process_files_fast(files_data)
            else:
                logger.info(
                    "Using streaming processing for PR #%s (%s files)",
                    pr_number,
                    len(files_data),
                )
                return self._process_files_streaming(files_data)

        except Exception as e:
            logger.error("Error processing files for PR #%s: %s", pr_number, e)
            raise

    def _process_files_fast(self, files_data: list[dict]) -> list[CodeDiffFile]:
        """Process all files at once for small PRs."""
        files = []
        validation_errors = []

        for i, file_data in enumerate(files_data):
            try:
                file = CodeDiffFile.model_validate(file_data)
                files.append(file)
            except ValidationError as e:
                error_msg = f"File {i + 1}: {e}"
                validation_errors.append(error_msg)
                logger.warning(error_msg)
                continue

        if validation_errors:
            logger.warning(
                "Validation errors in %s files: %s",
                len(validation_errors),
                validation_errors,
            )

        logger.info(
            "Fast processing completed: %s valid files out of %s",
            len(files),
            len(files_data),
        )
        return files

    def _process_files_streaming(self, files_data: list[dict]) -> list[CodeDiffFile]:
        """Process files in chunks for large PRs using ThreadPoolExecutor."""
        files = []
        validation_errors = []

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_file = {
                executor.submit(self._validate_file_sync, file_data, i + 1): i
                for i, file_data in enumerate(files_data)
            }

            for future in as_completed(future_to_file):
                try:
                    result = future.result()
                    if isinstance(result, CodeDiffFile):
                        files.append(result)
                except Exception as e:
                    file_index = future_to_file[future] + 1
                    error_msg = f"File {file_index}: {e}"
                    validation_errors.append(error_msg)
                    logger.warning(error_msg)

        if validation_errors:
            logger.warning(
                "Validation errors in %s files: %s",
                len(validation_errors),
                validation_errors,
            )

        logger.info(
            "Streaming processing completed: %s valid files out of %s",
            len(files),
            len(files_data),
        )
        return files

    def _validate_file_sync(self, file_data: dict, file_index: int) -> CodeDiffFile:
        """Validate a single file synchronously."""
        try:
            return CodeDiffFile.model_validate(file_data)
        except ValidationError as e:
            error_msg = f"File {file_index}: {e}"
            logger.warning(error_msg)
            raise ValidationError(error_msg) from e
