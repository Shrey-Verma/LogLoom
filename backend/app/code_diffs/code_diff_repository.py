import logging
from datetime import UTC, datetime

from app.auth.supabase.supabase_client import AsyncSupabaseClient, supabase_client
from app.code_diffs.hybrid_processor import HybridCodeDiffProcessor
from app.code_diffs.models import (
    CodeDiffFilters,
    CodeDiffResponse,
    CommitDiffFile,
    CommitDiffResponse,
    DetailedPRsResponse,
    DetailedPullRequestResponse,
    PaginatedCodeDiffsResponse,
    PRComment,
    PRReview,
    PullRequestDiff,
    PullRequestResponse,
)
from app.connections.providers.github.app_connection import GithubAppConnection

logger = logging.getLogger(__name__)


def _parse_github_date(date_str: str | None) -> datetime | None:
    """Parse a GitHub API date string to datetime object.

    GitHub API returns dates in ISO 8601 format, typically ending with 'Z' or timezone offset.
    """
    if not date_str:
        return None

    try:
        # Replace 'Z' with '+00:00' for timezone-aware parsing
        normalized = date_str.replace("Z", "+00:00")
        return datetime.fromisoformat(normalized)
    except (ValueError, AttributeError) as e:
        logger.warning("Failed to parse GitHub date '%s': %s", date_str, e)
        return None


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

    def get_detailed_pr_with_diffs(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        github_connection: GithubAppConnection,
    ) -> DetailedPullRequestResponse:
        """Get detailed PR with code diffs, comments, and reviews."""
        try:
            logger.info("Getting detailed PR data for #%s in %s/%s", pr_number, owner, repo)

            with github_connection:
                pr = github_connection.get_pull_request(owner, repo, pr_number)

                # Get code diffs
                files = self.processor.process_pull_request_files(
                    owner, repo, pr_number, github_connection
                )

                # Get comments
                comments_data = github_connection.get_pull_request_comments(owner, repo, pr_number)
                comments = []
                for comment in comments_data:
                    created_at = _parse_github_date(comment.get("created_at"))
                    if not created_at:
                        logger.warning("Skipping comment %s due to invalid created_at", comment.get("id"))
                        continue

                    # Skip if comment has no ID (shouldn't happen, but safety check)
                    comment_id = comment.get("id")
                    if not comment_id:
                        logger.warning("Skipping comment without ID")
                        continue

                    # Ensure user exists (should always be present, but safety check)
                    user_data = comment.get("user")
                    if not user_data:
                        logger.warning("Skipping comment %s without user data", comment_id)
                        continue

                    comments.append(
                        PRComment(
                            id=comment_id,
                            body=comment.get("body"),  # Can be None for deleted comments
                            user=user_data,
                            created_at=created_at,
                            updated_at=_parse_github_date(comment.get("updated_at")),
                            html_url=comment.get("html_url"),
                        )
                    )

                # Get reviews
                reviews_data = github_connection.get_pull_request_reviews(owner, repo, pr_number)
                reviews = []
                for review in reviews_data:
                    review_id = review.get("id")
                    if not review_id:
                        logger.warning("Skipping review without ID")
                        continue

                    user_data = review.get("user")
                    if not user_data:
                        logger.warning("Skipping review %s without user data", review_id)
                        continue

                    reviews.append(
                        PRReview(
                            id=review_id,
                            body=review.get("body"),
                            state=review.get("state", ""),
                            user=user_data,
                            submitted_at=_parse_github_date(review.get("submitted_at")),
                            html_url=review.get("html_url"),
                        )
                    )

                # Get commits (optional, for reference)
                commits_data = github_connection.get_pull_request_commits(owner, repo, pr_number)

                return DetailedPullRequestResponse(
                    pr_number=pr.number,
                    pr_title=pr.title,
                    pr_state=pr.state,
                    pr_created_at=pr.created_at,
                    pr_updated_at=pr.updated_at,
                    pr_merged_at=pr.merged_at,
                    pr_author=pr.user.login,
                    pr_html_url=pr.html_url,
                    pr_body=pr.body,
                    total_files_changed=pr.changed_files,
                    total_additions=pr.additions,
                    total_deletions=pr.deletions,
                    files=files,
                    comments=comments,
                    reviews=reviews,
                    commits=commits_data,
                )

        except Exception as e:
            logger.error(
                "Error getting detailed PR data for %s/%s#%s: %s", owner, repo, pr_number, e
            )
            raise

    def get_merged_prs_by_date_range(
        self,
        owner: str,
        repo: str,
        github_connection: GithubAppConnection,
        start_date: datetime,
        end_date: datetime,
    ) -> list:
        """Get merged PRs filtered by merge date within the specified range."""
        try:
            logger.info(
                "Getting merged PRs for %s/%s between %s and %s",
                owner,
                repo,
                start_date.isoformat(),
                end_date.isoformat(),
            )

            # Get all closed PRs (merged PRs are closed)
            all_prs = github_connection.list_pull_requests(owner, repo, state="closed")

            # Filter for merged PRs within date range
            merged_prs = [
                pr
                for pr in all_prs
                if pr.merged_at
                and pr.merged_at >= start_date
                and pr.merged_at <= end_date
            ]

            logger.info(
                "Found %s merged PRs in date range for %s/%s", len(merged_prs), owner, repo
            )
            return merged_prs

        except Exception as e:
            logger.error(
                "Error getting merged PRs by date range for %s/%s: %s", owner, repo, e
            )
            raise

    def get_commits_with_diffs_by_date_range(
        self,
        owner: str,
        repo: str,
        github_connection: GithubAppConnection,
        start_date: datetime,
        end_date: datetime,
        branch: str = "main",
    ) -> list[CommitDiffResponse]:
        """Get commits with diffs when no PRs exist in the date range."""
        try:
            logger.info(
                "Getting commits with diffs for %s/%s between %s and %s on branch %s",
                owner,
                repo,
                start_date.isoformat(),
                end_date.isoformat(),
                branch,
            )

            # Get commits by date range
            # GitHub API expects ISO 8601 format with 'Z' suffix (e.g., "2024-01-01T00:00:00Z")
            # Convert datetime to UTC and format as ISO with Z suffix
            if start_date.tzinfo is None:
                # If naive datetime, assume it's already UTC and add timezone info
                start_dt_utc = start_date.replace(tzinfo=UTC)
            else:
                # If timezone-aware, convert to UTC
                start_dt_utc = start_date.astimezone(UTC)
            
            if end_date.tzinfo is None:
                # If naive datetime, assume it's already UTC and add timezone info
                end_dt_utc = end_date.replace(tzinfo=UTC)
            else:
                # If timezone-aware, convert to UTC
                end_dt_utc = end_date.astimezone(UTC)
            
            start_date_str = start_dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
            end_date_str = end_dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
            
            commits_data = github_connection.get_commits_by_date_range(
                owner, repo, branch, start_date_str, end_date_str
            )

            commit_responses = []
            for commit_data in commits_data:
                try:
                    commit_sha = commit_data.get("sha")
                    if not commit_sha:
                        continue

                    # Get detailed commit with diffs
                    commit_details = github_connection.get_commit_details(owner, repo, commit_sha)

                    # Process files
                    files_data = commit_details.get("files", [])
                    files = [
                        CommitDiffFile(
                            filename=file.get("filename", ""),
                            status=file.get("status", ""),
                            additions=file.get("additions", 0),
                            deletions=file.get("deletions", 0),
                            changes=file.get("changes", 0),
                            patch=file.get("patch", "")[:1500] if file.get("patch") else None,
                            previous_filename=file.get("previous_filename"),
                        )
                        for file in files_data
                    ]

                    commit_info = commit_details.get("commit", {})
                    author_date = _parse_github_date(
                        commit_info.get("author", {}).get("date")
                    )
                    if not author_date:
                        logger.warning("Skipping commit %s due to invalid author date", commit_sha)
                        continue

                    # Get html_url from commit_data (list response) or commit_details
                    html_url = commit_data.get("html_url") or commit_details.get("html_url", "")
                    
                    commit_response = CommitDiffResponse(
                        sha=commit_sha,
                        message=commit_info.get("message", ""),
                        author=commit_info.get("author", {}),
                        committer=commit_info.get("committer", {}),
                        date=author_date,
                        html_url=html_url,
                        files=files,
                        stats=commit_details.get("stats"),
                    )
                    commit_responses.append(commit_response)

                except Exception as e:
                    logger.warning("Error processing commit %s: %s", commit_data.get("sha"), e)
                    continue

            logger.info(
                "Processed %s commits with diffs for %s/%s",
                len(commit_responses),
                owner,
                repo,
            )
            return commit_responses

        except Exception as e:
            logger.error(
                "Error getting commits with diffs by date range for %s/%s: %s", owner, repo, e
            )
            raise

    def get_detailed_prs_for_changelog(
        self,
        owner: str,
        repo: str,
        github_connection: GithubAppConnection,
        start_date: datetime,
        end_date: datetime,
        branch: str = "main",
    ) -> DetailedPRsResponse:
        """Main method that handles PR vs commit logic for changelog generation."""
        try:
            logger.info(
                "Getting detailed PRs/commits for changelog: %s/%s between %s and %s",
                owner,
                repo,
                start_date.isoformat(),
                end_date.isoformat(),
            )

            # First, try to get merged PRs in the date range
            merged_prs = self.get_merged_prs_by_date_range(
                owner, repo, github_connection, start_date, end_date
            )

            if merged_prs:
                # Process each merged PR to get detailed information
                detailed_prs = []
                for pr in merged_prs:
                    try:
                        detailed_pr = self.get_detailed_pr_with_diffs(
                            owner, repo, pr.number, github_connection
                        )
                        detailed_prs.append(detailed_pr)
                    except Exception as e:
                        logger.warning("Error getting detailed PR #%s: %s", pr.number, e)
                        continue

                logger.info(
                    "Returning %s detailed PRs for %s/%s", len(detailed_prs), owner, repo
                )

                return DetailedPRsResponse(
                    source_type="pull_requests",
                    start_date=start_date,
                    end_date=end_date,
                    pull_requests=detailed_prs,
                    commits=None,
                    total_count=len(detailed_prs),
                    processing_info={
                        "method": "pull_requests",
                        "timestamp": datetime.now(UTC).isoformat(),
                        "prs_processed": len(detailed_prs),
                    },
                )
            else:
                # Fallback to commits
                logger.info(
                    "No merged PRs found, falling back to commits for %s/%s", owner, repo
                )
                commits = self.get_commits_with_diffs_by_date_range(
                    owner, repo, github_connection, start_date, end_date, branch
                )

                return DetailedPRsResponse(
                    source_type="commits",
                    start_date=start_date,
                    end_date=end_date,
                    pull_requests=None,
                    commits=commits,
                    total_count=len(commits),
                    processing_info={
                        "method": "commits",
                        "timestamp": datetime.now(UTC).isoformat(),
                        "commits_processed": len(commits),
                        "branch": branch,
                    },
                )

        except Exception as e:
            logger.error(
                "Error getting detailed PRs for changelog for %s/%s: %s", owner, repo, e
            )
            raise
