import base64
import binascii
import contextlib
import logging
import time
from pathlib import Path
from types import TracebackType
from typing import Self

import jwt
import requests
from pydantic import BaseModel, Field, PrivateAttr
from starlette import status

from app.connections.models import ConnectionHealth
from app.connections.providers.github.models import GitRepository, PullRequest
from settings import settings

logger = logging.getLogger(__name__)

AUTH_REQUEST_TIMEOUT_SECONDS = 10


class GithubAppConnection(BaseModel):
    """GitHub App connection data model for SSO authentication."""

    installation_access_token: str
    token_type: str = Field(default="token", description="GitHub token type")
    expires_at: str | None = None
    installation_id: str | None = None

    _session: requests.Session | None = PrivateAttr(default=None)

    def __enter__(self) -> Self:
        """Context manager entry."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        _exc_tb: TracebackType | None,
    ) -> None:
        """Context manager exit with cleanup."""
        if hasattr(self, "_session") and self._session:
            with contextlib.suppress(Exception):
                self._session.close()

    @classmethod
    def create_jwt_token(cls) -> str:
        """Create a JWT token for GitHub App authentication."""
        if not settings.github_app_id:
            raise ValueError("GitHub App ID is not set")

        if not settings.github_app_private_key_path:
            raise ValueError("GitHub App private key path is not set")

        # Read the private key from PEM file
        private_key_path = Path(settings.github_app_private_key_path)
        if not private_key_path.exists():
            raise ValueError(f"Private key file not found: {private_key_path}")

        with private_key_path.open() as key_file:
            private_key = key_file.read()

        # Create JWT payload
        now = int(time.time())
        payload = {
            "iat": now - 60,  # Issued at time (60 seconds ago to account for clock skew)
            "exp": now + (10 * 60),  # Expires in 10 minutes
            "iss": settings.github_app_id,  # GitHub App ID
        }

        # Generate JWT token
        token = jwt.encode(payload, private_key, algorithm="RS256")
        return token

    @classmethod
    def get_installation_access_token(cls, installation_id: str) -> Self:
        """Get an installation access token for the GitHub App."""
        jwt_token = cls.create_jwt_token()

        # Use provided installation_id or fall back to settings
        inst_id = installation_id
        if not inst_id:
            raise ValueError("GitHub App installation ID is not set")

        headers = {
            "Authorization": f"Bearer {jwt_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitHub-App-SSO",
        }

        response = requests.post(
            f"https://api.github.com/app/installations/{inst_id}/access_tokens",
            headers=headers,
            timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()

        token_data = response.json()
        return cls(
            installation_access_token=token_data["token"],
            expires_at=token_data.get("expires_at"),
            installation_id=inst_id,
        )

    @classmethod
    def from_installation_id(cls, installation_id: str) -> Self:
        """Create connection from installation ID."""
        return cls.get_installation_access_token(installation_id)

    def check_connection_health(self) -> ConnectionHealth:
        """Check if the connection is healthy."""
        try:
            response = self._get_session().get(
                "https://api.github.com/installation/repositories",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )

            if response.status_code == status.HTTP_401_UNAUTHORIZED:
                error_msg = "Invalid GitHub App credentials or expired token"
                logger.error(error_msg)
                return ConnectionHealth(healthy=False, error=error_msg)

            response.raise_for_status()
            return ConnectionHealth(healthy=True, error=None)

        except requests.RequestException as e:
            error_msg = f"Error checking GitHub App connection: {e!s}"
            logger.error(error_msg)
            return ConnectionHealth(healthy=False, error=error_msg)

    def _get_session(self) -> requests.Session:
        """Get or create a requests session with authentication."""
        if not self._session:
            self._session = requests.Session()
            self._session.headers.update(
                {
                    "Authorization": f"token {self.installation_access_token}",
                    "Accept": "application/vnd.github.v3+json",
                    "User-Agent": "GitHub-App-SSO",
                }
            )
        return self._session

    def __del__(self) -> None:
        """Cleanup method to close the session when the object is destroyed."""
        if hasattr(self, "_session") and self._session:
            with contextlib.suppress(Exception):
                self._session.close()

    def list_repositories(self) -> list[GitRepository]:
        """List repositories accessible to the GitHub App installation."""
        try:
            repositories = []
            page = 1

            while True:
                response = self._get_session().get(
                    "https://api.github.com/installation/repositories",
                    params={"page": page, "per_page": 100},
                    timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
                )
                response.raise_for_status()

                data = response.json()
                repos = data.get("repositories", [])

                if not repos:
                    break

                repositories.extend([GitRepository.model_validate(repo) for repo in repos])
                page += 1

            return repositories

        except requests.RequestException as e:
            error_msg = f"Error listing repositories: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from None

    def get_repository(self, owner: str, repo: str) -> GitRepository:
        """Get details for a specific repository."""
        try:
            response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return GitRepository.model_validate(response.json())
        except requests.RequestException as e:
            error_msg = f"Error getting repository details: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from None

    def list_pull_requests(self, owner: str, repo: str, state: str = "all") -> list[PullRequest]:
        """Get pull requests for a specific repository."""
        try:
            prs = []
            page = 1
            max_pages = 5

            while page <= max_pages:
                try:
                    response = self._get_session().get(
                        f"https://api.github.com/repos/{owner}/{repo}/pulls",
                        params={"state": state, "page": page, "per_page": 100},
                        timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
                    )

                    if (
                        response.status_code == status.HTTP_403_FORBIDDEN
                        and "X-RateLimit-Remaining" in response.headers
                    ):
                        remaining = int(response.headers["X-RateLimit-Remaining"])
                        if remaining == 0:
                            reset_time = int(response.headers["X-RateLimit-Reset"])
                            wait_time = reset_time - int(time.time())
                            if wait_time > 0:
                                logger.warning("Rate limit exceeded, waiting %s seconds", wait_time)
                                time.sleep(min(wait_time, 60))  # Wait up to 60 seconds
                                continue

                    response.raise_for_status()
                    data = response.json()

                    if not data:
                        break

                    for pr_data in data:
                        try:
                            # Add default values for missing fields
                            pr_data.setdefault("merged", False)
                            pr_data.setdefault("mergeable", None)
                            pr_data.setdefault("comments", 0)
                            pr_data.setdefault("review_comments", 0)
                            pr_data.setdefault("commits", 0)
                            pr_data.setdefault("additions", 0)
                            pr_data.setdefault("deletions", 0)
                            pr_data.setdefault("changed_files", 0)

                            try:
                                detailed_pr = self.get_pull_request(owner, repo, pr_data["number"])
                                pr_data.update(
                                    {
                                        "merged": detailed_pr.merged,
                                        "mergeable": detailed_pr.mergeable,
                                        "comments": detailed_pr.comments,
                                        "review_comments": detailed_pr.review_comments,
                                        "commits": detailed_pr.commits,
                                        "additions": detailed_pr.additions,
                                        "deletions": detailed_pr.deletions,
                                        "changed_files": detailed_pr.changed_files,
                                    }
                                )
                            except Exception as e:
                                logger.warning("Error getting detailed PR info: %s", e)

                            pr = PullRequest.model_validate(pr_data)
                            prs.append(pr)
                        except Exception as e:
                            logger.warning("Error parsing PR data: %s", e)
                            continue

                    page += 1
                    time.sleep(1)

                except requests.RequestException as e:
                    logger.error("Error fetching PRs page %s: %s", page, e)
                    break

            return prs

        except Exception as e:
            error_msg = f"Error listing pull requests: {e}"
            logger.error(error_msg)
            raise ValueError(error_msg) from None

    def get_pull_request(self, owner: str, repo: str, pr_number: int) -> PullRequest:
        """Get details for a specific pull request."""
        try:
            response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return PullRequest.model_validate(response.json())
        except requests.RequestException as e:
            error_msg = f"Error getting pull request details: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from None

    def get_pull_request_comments(self, owner: str, repo: str, pr_number: int) -> list[dict]:
        """Get comments for a specific pull request."""
        try:
            response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/comments",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            comments = response.json()
            return comments  # Return raw comments list instead of trying to validate as PullRequest
        except requests.RequestException as e:
            error_msg = f"Error getting pull request comments: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e

    def get_pull_request_commits(self, owner: str, repo: str, pr_number: int) -> list[dict]:
        """Get commits for a specific pull request."""
        try:
            response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/commits",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            commits = response.json()
            return commits  # Return raw commits list
        except requests.RequestException as e:
            error_msg = f"Error getting pull request commits: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e

    def get_pull_request_reviews(self, owner: str, repo: str, pr_number: int) -> list[dict]:
        """Get reviews for a specific pull request."""
        try:
            response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/reviews",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            reviews = response.json()
            return reviews  # Return raw reviews list
        except requests.RequestException as e:
            error_msg = f"Error getting pull request reviews: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e

    def get_pull_request_files(self, owner: str, repo: str, pr_number: int) -> list[dict]:
        """Get files for a specific pull request."""
        try:
            response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            files = response.json()
            return files  # Return raw files list
        except requests.RequestException as e:
            error_msg = f"Error getting pull request files: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e

    def get_pull_request_last_commit(self, owner: str, repo: str, pr_number: int) -> dict | None:
        """Get last commit for a specific pull request."""
        try:
            # Get the commits for the PR
            commits = self.get_pull_request_commits(owner, repo, pr_number)

            if commits:
                # Get details of the last commit
                last_commit_sha = commits[-1]["sha"]
                commit_response = self._get_session().get(
                    f"https://api.github.com/repos/{owner}/{repo}/commits/{last_commit_sha}",
                    timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
                )
                commit_response.raise_for_status()
                commit_details = commit_response.json()
                return commit_details  # Return raw commit details
            else:
                return None
        except requests.RequestException as e:
            error_msg = f"Error getting pull request last commit: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e

    def get_app_installations(self) -> list[dict]:
        """Get all installations for the GitHub App (requires App-level authentication)."""
        try:
            jwt_token = self.create_jwt_token()
            headers = {
                "Authorization": f"Bearer {jwt_token}",
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "GitHub-App-SSO",
            }

            response = requests.get(
                "https://api.github.com/app/installations",
                headers=headers,
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return response.json()

        except requests.RequestException as e:
            error_msg = f"Error getting app installations: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e

    def get_commits_by_date_range(
        self, owner: str, repo: str, branch: str, since: str, until: str
    ) -> list[dict]:
        """Get commits for a specific branch within a date range."""
        try:
            commits = []
            page = 1

            while True:
                response = self._get_session().get(
                    f"https://api.github.com/repos/{owner}/{repo}/commits",
                    params={
                        "sha": branch,
                        "since": since,
                        "until": until,
                        "page": page,
                        "per_page": 100,
                    },
                    timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
                )
                response.raise_for_status()

                page_commits = response.json()
                if not page_commits:
                    break

                commits.extend(page_commits)
                page += 1

            return commits

        except requests.RequestException as e:
            error_msg = f"Error getting commits by date range: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e

    def get_commit_details(self, owner: str, repo: str, commit_sha: str) -> dict:
        """Get detailed information for a specific commit including diffs."""
        try:
            response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/commits/{commit_sha}",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return response.json()

        except requests.RequestException as e:
            error_msg = f"Error getting commit details: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e

    def get_commit_diff_summary(self, owner: str, repo: str, commit_sha: str) -> dict:
        """Get a summary of changes for a specific commit."""
        try:
            commit_details = self.get_commit_details(owner, repo, commit_sha)

            # Extract summary information
            summary = {
                "sha": commit_details.get("sha", ""),
                "message": commit_details.get("commit", {}).get("message", ""),
                "author": {
                    "name": commit_details.get("commit", {}).get("author", {}).get("name", ""),
                    "email": commit_details.get("commit", {}).get("author", {}).get("email", ""),
                    "date": commit_details.get("commit", {}).get("author", {}).get("date", ""),
                },
                "committer": {
                    "name": commit_details.get("commit", {}).get("committer", {}).get("name", ""),
                    "email": commit_details.get("commit", {}).get("committer", {}).get("email", ""),
                    "date": commit_details.get("commit", {}).get("committer", {}).get("date", ""),
                },
                "stats": commit_details.get("stats", {}),
                "files": [],
            }

            # Process files with limited diff content
            files = commit_details.get("files", [])
            for file in files:
                file_summary = {
                    "filename": file.get("filename", ""),
                    "status": file.get("status", ""),  # added, modified, removed, renamed
                    "additions": file.get("additions", 0),
                    "deletions": file.get("deletions", 0),
                    "changes": file.get("changes", 0),
                    "patch": file.get("patch", "")[:1500]
                    if file.get("patch")
                    else "",  # Limit patch size
                }
                summary["files"].append(file_summary)

            return summary

        except requests.RequestException as e:
            error_msg = f"Error getting commit diff summary: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e

    def get_repository_readme(self, owner: str, repo: str) -> dict[str, str]:
        """Get the README file content for a repository."""
        response = self._get_session().get(
            f"https://api.github.com/repos/{owner}/{repo}/readme",
            timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
        )

        response.raise_for_status()
        readme_data = response.json()

        if readme_data.get("content") is None:
            return None

        # Safely decode the base64 content
        content_b64 = readme_data.get("content", "")
        if not content_b64:
            logger.warning("README file has no content for %s/%s", owner, repo)
            content = ""
        else:
            try:
                # Remove any whitespace/newlines that GitHub adds to base64 content
                content_b64_clean = content_b64.replace("\n", "").replace("\r", "").replace(" ", "")
                content = base64.b64decode(content_b64_clean).decode("utf-8")
            except (binascii.Error, UnicodeDecodeError) as decode_error:
                logger.error(
                    "Failed to decode README content for %s/%s: %s", owner, repo, decode_error
                )
                raise ValueError(
                    f"Failed to decode README content: {decode_error}"
                ) from decode_error

        return {
            "name": readme_data.get("name", ""),
            "path": readme_data.get("path", ""),
            "sha": readme_data.get("sha", ""),
            "size": readme_data.get("size", 0),
            "url": readme_data.get("url", ""),
            "html_url": readme_data.get("html_url", ""),
            "git_url": readme_data.get("git_url", ""),
            "download_url": readme_data.get("download_url", ""),
            "type": readme_data.get("type", ""),
            "content": content,
            "encoding": readme_data.get("encoding", ""),
        }
