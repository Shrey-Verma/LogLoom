import logging
import time
from pathlib import Path
from typing import Self
from typing import List

import jwt
import requests
from pydantic import BaseModel, Field, PrivateAttr
from starlette import status

from app.connections.github.models import GitRepository, AISummary, PullRequest
from app.connections.models import ConnectionHealth
from settings import settings

logger = logging.getLogger(__name__)

AUTH_REQUEST_TIMEOUT_SECONDS = 10


class GitHubAppConnectionData(BaseModel):
    """GitHub App connection data model for SSO authentication."""

    installation_access_token: str
    token_type: str = Field(default="token", description="GitHub token type")
    expires_at: str | None = None
    installation_id: str | None = None

    _session: requests.Session | None = PrivateAttr(default=None)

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
    def get_installation_access_token(cls, installation_id: str | None = None) -> Self:
        """Get an installation access token for the GitHub App."""
        jwt_token = cls.create_jwt_token()

        # Use provided installation_id or fall back to settings
        inst_id = installation_id or settings.github_app_installation_id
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

    def list_pull_requests(
        self, owner: str, repo: str, state: str = "all"
    ) -> List[PullRequest]:
        """Get pull requests for a specific repository."""
        try:
            prs = []
            page = 1
            while True:
                response = self._get_session().get(
                    f"https://api.github.com/repos/{owner}/{repo}/pulls",
                    params={"state": state, "page": page, "per_page": 100},
                    timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
                )
                response.raise_for_status()

                page_prs = response.json()
                if not page_prs:
                    break

                # Get detailed PR data for each PR
                for pr_summary in page_prs:
                    pr_response = self._get_session().get(
                        pr_summary["url"], timeout=AUTH_REQUEST_TIMEOUT_SECONDS
                    )
                    pr_response.raise_for_status()
                    prs.append(PullRequest.model_validate(pr_response.json()))

                page += 1

            return prs

        except requests.RequestException as e:
            error_msg = f"Error getting pull requests: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from None

    def get_pull_request(self, owner: str, repo: str, pr_number: int) -> PullRequest:
        """Get details for a specific pull request."""
        try:
            # Get PR details
            response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            pr_data = response.json()

            return PullRequest.model_validate(pr_data)
        except requests.RequestException as e:
            error_msg = f"Error getting pull request details: {e!s}"
            logger.error(error_msg)
            raise ValueError(error_msg) from None

    def get_pull_request_comments(self, owner: str, repo: str, pr_number: int) -> PullRequest:
        """Get details for a specific pull request."""
        try:
            # Get comments for a specific pull request
            comments_response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/comments",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            comments_response.raise_for_status()
            comments = comments_response.json()
            
            return PullRequest.model_validate(comments)
        except requests.RequestException as e:
            error_msg = f"Error getting pull request comments: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg)

    def get_pull_request_commits(self, owner: str, repo: str, pr_number: int) -> PullRequest:
        """Get details for a specific pull request."""
        try:
            # Get commits for a specific pull request
            commits_response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/commits",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            commits_response.raise_for_status()
            commits = commits_response.json()
            
            return PullRequest.model_validate(commits)
        except requests.RequestException as e:
            error_msg = f"Error getting pull request commits: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg)
    
    def get_pull_request_reviews(self, owner: str, repo: str, pr_number: int) -> PullRequest:
        """Get details for a specific pull request."""
        try:
            # Get reviews for a specific pull request
            reviews_response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/reviews",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
            )
            reviews_response.raise_for_status()
            reviews = reviews_response.json()
            
            return PullRequest.model_validate(reviews)
        except requests.RequestException as e:
            error_msg = f"Error getting pull request reviews: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg)

    def get_pull_request_files(self, owner: str, repo: str, pr_number: int) -> PullRequest:
        """Get details for a specific pull request."""
        try:
            # Get files for a specific pull request
            files_response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS,  
            )
            files_response.raise_for_status()
            files = files_response.json()
            
            return PullRequest.model_validate(files)
        except requests.RequestException as e: 
            error_msg = f"Error getting pull request files: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg)

    def get_pull_request_last_commit(self, owner: str, repo: str, pr_number: int) -> PullRequest:
        try:
            commits = self.get_pull_request_commits(owner, repo, pr_number).commits
            last_commit = commits[-1] if commits else {}
            commit_sha = last_commit.get("sha", "")
            if commit_sha:
                commit_details_response = self._get_session().get(
                    f"https://api.github.com/repos/{owner}/{repo}/commits/{commit_sha}",
                    timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
                )
                commit_details_response.raise_for_status()
                commit_details = commit_details_response.json()
            else:
                commit_details = {}
                
            return PullRequest.model_validate(commit_details)
        except requests.RequestException as e:
            error_msg = f"Error getting pull request last commit: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg)

    def get_app_installations(self) -> List[dict]:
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
            raise ValueError(error_msg) from None
            