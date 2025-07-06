from datetime import datetime

from pydantic import BaseModel


class GitUser(BaseModel):
    """Model representing a GitHub user."""

    login: str
    id: int
    avatar_url: str | None
    html_url: str


class PullRequest(BaseModel):
    """Model representing a GitHub Pull Request."""

    number: int
    title: str
    state: str
    created_at: datetime
    updated_at: datetime
    merged_at: datetime | None = None
    html_url: str
    user: GitUser
    body: str | None = None
    draft: bool = False
    merged: bool = False
    mergeable: bool | None = None
    comments: int = 0
    review_comments: int = 0
    commits: int = 0
    additions: int = 0
    deletions: int = 0
    changed_files: int = 0
    files: list | None = None


class GitRepository(BaseModel):
    """Model representing a Git repository."""

    name: str
    full_name: str
    description: str | None
    private: bool
    html_url: str
    clone_url: str
    default_branch: str


class AISummary(BaseModel):
    """Model representing AI Summary of a GitHub Pull Request."""

    summary: str


class GithubAppInstallationConnectionData(BaseModel):
    """Model representing data for a GitHub connection."""

    installation_id: str
