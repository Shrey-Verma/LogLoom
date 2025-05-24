import logging
from typing import Self, List, Optional
from datetime import datetime
from pydantic import BaseModel, PrivateAttr
from settings import settings
from models import ConnectionHealth, OAuthConfig, OAuthParams
import requests
from starlette import status

logger = logging.getLogger(__name__)

AUTH_REQUEST_TIMEOUT_SECONDS = 3

class GitUser(BaseModel):
    """Model representing a GitHub user."""
    login: str
    id: int
    avatar_url: Optional[str]
    html_url: str

class PullRequest(BaseModel):
    """Model representing a GitHub Pull Request."""
    number: int
    title: str
    state: str
    created_at: datetime
    updated_at: datetime
    html_url: str
    user: GitUser
    body: Optional[str]
    draft: bool
    merged: bool
    mergeable: Optional[bool]
    comments: int
    review_comments: int
    commits: int
    additions: int
    deletions: int
    changed_files: int

class GitRepository(BaseModel):
    """Model representing a Git repository."""
    name: str
    full_name: str
    description: Optional[str]
    private: bool
    html_url: str
    clone_url: str
    default_branch: str

class GitConnectionData(BaseModel):
    """Git connection data model."""
    access_token: str
    token_type: str
    scope: str | None = None
    
    _session: requests.Session | None = PrivateAttr(default=None)

    @classmethod
    def oauth_config(cls) -> OAuthConfig:
        """Get OAuth configuration for Git."""
        if not settings.git_client_id:
            raise ValueError("Git client ID is not set")

        return OAuthConfig(
            endpoint="https://github.com/login/oauth/authorize",
            params=OAuthParams(
                client_id=settings.git_client_id,
                redirect_uri=f"{settings.base_url}/auth",
                additional_params={
                    "scope": "repo user",  # Permissions for repository and user data
                    "response_type": "code",
                },
            ),
        )

    def check_connection_health(self) -> ConnectionHealth:
        """Check if the connection is healthy."""
        try:
            response = self._get_session().get(
                "https://api.github.com/user",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS
            )
            
            if response.status_code == status.HTTP_401_UNAUTHORIZED:
                error_msg = "Invalid Git credentials"
                logger.error(error_msg)
                return ConnectionHealth(healthy=False, error=error_msg)
                
            response.raise_for_status()
            return ConnectionHealth(healthy=True, error=None)
            
        except requests.RequestException as e:
            error_msg = f"Error checking Git connection: {str(e)}"
            logger.error(error_msg)
            return ConnectionHealth(healthy=False, error=error_msg)

    def _get_session(self) -> requests.Session:
        """Get or create a requests session with authentication."""
        if not self._session:
            self._session = requests.Session()
            self._session.headers.update({
                "Authorization": f"Bearer {self.access_token}",
                "Accept": "application/vnd.github.v3+json"
            })
        return self._session

    def list_repositories(self) -> List[GitRepository]:
        """List repositories accessible to the authenticated user."""
        try:
            response = self._get_session().get(
                "https://api.github.com/user/repos",
                params={"sort": "updated"},
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS
            )
            response.raise_for_status()
            return [GitRepository.model_validate(repo) for repo in response.json()]
        except requests.RequestException as e:
            error_msg = f"Error listing repositories: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg)

    @classmethod
    def oauth_flow(cls, code: str, code_verifier: str | None = None) -> Self:
        """Get connection data from GitHub API using the oauth code."""
        github_oauth2_endpoint = "https://github.com/login/oauth/access_token"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

        client_id = settings.git_client_id
        client_secret = settings.git_client_secret

        if not client_id or not client_secret:
            err_msg = "Error retrieving Git credentials, missing client_id or client_secret."
            raise ValueError(err_msg)

        data = {
            "client_id": client_id,
            "client_secret": client_secret,
            "code": code,
            "redirect_uri": f"{settings.base_url}/auth"
        }

        response = requests.post(
            github_oauth2_endpoint,
            headers=headers,
            json=data,
            timeout=AUTH_REQUEST_TIMEOUT_SECONDS
        )
        response.raise_for_status()

        return cls.model_validate_json(response.text)

    def get_repository(self, owner: str, repo: str) -> GitRepository:
        """Get details for a specific repository."""
        try:
            response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS
            )
            response.raise_for_status()
            return GitRepository.model_validate(response.json())
        except requests.RequestException as e:
            error_msg = f"Error getting repository details: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg)

    def get_pull_requests(self, owner: str, repo: str, state: str = "all") -> List[PullRequest]:
        """Get pull requests for a specific repository.
        
        Args:
            owner: Repository owner (user or organization)
            repo: Repository name
            state: PR state to filter by ('open', 'closed', 'all')
        """
        try:
            prs = []
            page = 1
            while True:
                response = self._get_session().get(
                    f"https://api.github.com/repos/{owner}/{repo}/pulls",
                    params={
                        "state": state,
                        "page": page,
                        "per_page": 100
                    },
                    timeout=AUTH_REQUEST_TIMEOUT_SECONDS
                )
                response.raise_for_status()
                
                page_prs = response.json()
                if not page_prs:
                    break
                    
                # Get detailed PR data for each PR
                for pr_summary in page_prs:
                    pr_response = self._get_session().get(
                        pr_summary["url"],
                        timeout=AUTH_REQUEST_TIMEOUT_SECONDS
                    )
                    pr_response.raise_for_status()
                    prs.append(PullRequest.model_validate(pr_response.json()))
                
                page += 1
                
            return prs
            
        except requests.RequestException as e:
            error_msg = f"Error getting pull requests: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg)

    def get_pull_request(self, owner: str, repo: str, pr_number: int) -> PullRequest:
        """Get details for a specific pull request."""
        try:
            response = self._get_session().get(
                f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}",
                timeout=AUTH_REQUEST_TIMEOUT_SECONDS
            )
            response.raise_for_status()
            return PullRequest.model_validate(response.json())
        except requests.RequestException as e:
            error_msg = f"Error getting pull request details: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg) 