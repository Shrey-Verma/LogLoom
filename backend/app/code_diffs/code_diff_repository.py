import logging
from datetime import UTC, datetime

from app.auth.supabase.supabase_client import AsyncSupabaseClient, supabase_client
from app.code_diffs.hybrid_processor import HybridCodeDiffProcessor
from app.code_diffs.models import (
    CodeDiffFilters,
    CodeDiffResponse,
    PaginatedCodeDiffsResponse,
    PullRequestDiff,
    PullRequestResponse,
)
from app.connections.providers.github.app_connection import GithubAppConnection

logger = logging.getLogger(__name__)


class CodeDiffRepository:
    """Repository for managing code diffs and pull request data."""

    _TABLE_NAME = "code_diffs"
    _CACHE_TTL = 3600

    def __init__(self, client: AsyncSupabaseClient | None = None) -> None:
        """Initialize the CodeDiffRepository."""
        self.client = client or supabase_client()
        self.processor = HybridCodeDiffProcessor()

    async def get_pull_request_data(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        github_connection: GithubAppConnection,
    ) -> PullRequestResponse:
        """Get pull request data without code diffs."""
        try:
            logger.info("Getting PR data for #%s in %s/%s", pr_number, owner, repo)

            pr = github_connection.get_pull_request(owner, repo, pr_number)

            return PullRequestResponse(
                number=pr.number,
                title=pr.title,
                state=pr.state,
                created_at=pr.created_at,
                updated_at=pr.updated_at,
                merged_at=pr.merged_at,
                html_url=pr.html_url,
                author=pr.user.login,
                author_avatar_url=pr.user.avatar_url,
                author_html_url=pr.user.html_url,
                body=pr.body,
                draft=pr.draft,
                merged=pr.merged,
                mergeable=pr.mergeable,
                comments=pr.comments,
                review_comments=pr.review_comments,
                commits=pr.commits,
                additions=pr.additions,
                deletions=pr.deletions,
                changed_files=pr.changed_files,
            )

        except Exception as e:
            logger.error("Error getting PR data for %s/%s#%s: %s", owner, repo, pr_number, e)
            raise

    def get_code_diffs_for_pr(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        github_connection: GithubAppConnection,
    ) -> CodeDiffResponse:
        """Get code diffs for a specific pull request using hybrid processing."""
        try:
            logger.info("Getting code diffs for PR #%s in %s/%s", pr_number, owner, repo)

            with github_connection:
                pr = github_connection.get_pull_request(owner, repo, pr_number)

                files = self.processor.process_pull_request_files(
                    owner, repo, pr_number, github_connection
                )

                processing_method = (
                    "fast" if len(files) <= self.processor.small_pr_threshold else "streaming"
                )

                return CodeDiffResponse(
                    pr_number=pr_number,
                    total_files_changed=pr.changed_files,
                    total_additions=pr.additions,
                    total_deletions=pr.deletions,
                    files=files,
                    processing_info={
                        "file_count": len(files),
                        "processing_method": processing_method,
                        "small_pr_threshold": self.processor.small_pr_threshold,
                        "chunk_size": self.processor.chunk_size,
                        "timestamp": datetime.now(UTC).isoformat(),
                    },
                )

        except Exception as e:
            logger.error("Error getting code diffs for %s/%s#%s: %s", owner, repo, pr_number, e)
            raise

    def get_single_pr_diff(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        github_connection: GithubAppConnection,
    ) -> PullRequestDiff:
        """Get detailed code diff for a specific pull request using hybrid processing."""
        try:
            logger.info("Getting complete diff for PR #%s in %s/%s", pr_number, owner, repo)

            with github_connection:
                pr = github_connection.get_pull_request(owner, repo, pr_number)

                files = self.processor.process_pull_request_files(
                    owner, repo, pr_number, github_connection
                )

                return PullRequestDiff(
                    pr_number=pr.number,
                    pr_title=pr.title,
                    pr_state=pr.state,
                    pr_created_at=pr.created_at,
                    pr_updated_at=pr.updated_at,
                    pr_merged_at=pr.merged_at,
                    pr_author=pr.user.login,
                    pr_html_url=pr.html_url,
                    total_files_changed=pr.changed_files,
                    total_additions=pr.additions,
                    total_deletions=pr.deletions,
                    files=files,
                )

        except Exception as e:
            logger.error("Error getting PR diff for %s/%s#%s: %s", owner, repo, pr_number, e)
            raise

    def get_paginated_code_diffs(
        self,
        owner: str,
        repo: str,
        github_connection: GithubAppConnection,
        page: int = 1,
        per_page: int = 10,
        filters: CodeDiffFilters | None = None,
    ) -> PaginatedCodeDiffsResponse:
        """Get paginated code diffs for a repository."""
        try:
            state_filter = filters.state if filters and filters.state else "all"
            pull_requests = github_connection.list_pull_requests(
                owner=owner, repo=repo, state=state_filter
            )

            if filters:
                pull_requests = self._apply_filters(pull_requests, filters)

            total_count = len(pull_requests)
            start_idx = (page - 1) * per_page
            end_idx = start_idx + per_page
            paginated_prs = pull_requests[start_idx:end_idx]

            pull_request_diffs = []
            for pr in paginated_prs:
                try:
                    diff = self.get_single_pr_diff(owner, repo, pr.number, github_connection)
                    pull_request_diffs.append(diff)
                except Exception as e:
                    logger.warning("Error getting diff for PR %s: %s", pr.number, e)
                    continue

            pagination = {
                "page": page,
                "per_page": per_page,
                "total_count": total_count,
                "total_pages": (total_count + per_page - 1) // per_page,
                "has_next": end_idx < total_count,
                "has_previous": page > 1,
            }

            return PaginatedCodeDiffsResponse(
                pull_requests=pull_request_diffs,
                pagination=pagination,
                total_count=total_count,
                page=page,
                per_page=per_page,
                has_next=pagination["has_next"],
                has_previous=pagination["has_previous"],
            )

        except Exception as e:
            logger.error("Error getting paginated code diffs: %s", e)
            raise

    def _apply_filters(self, pull_requests: list, filters: CodeDiffFilters) -> list:
        """Apply filters to pull requests."""
        filtered_prs = pull_requests

        if filters.author:
            filtered_prs = [pr for pr in filtered_prs if pr.user.login == filters.author]

        if filters.date_from:
            filtered_prs = [pr for pr in filtered_prs if pr.created_at >= filters.date_from]

        if filters.date_to:
            filtered_prs = [pr for pr in filtered_prs if pr.created_at <= filters.date_to]

        if filters.min_additions:
            filtered_prs = [pr for pr in filtered_prs if pr.additions >= filters.min_additions]

        if filters.min_deletions:
            filtered_prs = [pr for pr in filtered_prs if pr.deletions >= filters.min_deletions]

        return filtered_prs
