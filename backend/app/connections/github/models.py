from datetime import datetime
from typing import Optional

from pydantic import BaseModel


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
