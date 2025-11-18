from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class CodeDiffFile(BaseModel):
    """Model representing a file with code changes in a pull request."""

    sha: str
    filename: str
    status: str  # added, removed, modified, renamed
    additions: int
    deletions: int
    changes: int
    blob_url: str
    raw_url: str
    contents_url: str
    patch: str | None = None
    previous_filename: str | None = None

    model_config = ConfigDict(from_attributes=True)


class CodeDiffHunk(BaseModel):
    """Model representing a hunk of code changes within a file."""

    hunk_id: str
    file_sha: str
    filename: str
    start_line: int
    end_line: int
    additions: int
    deletions: int
    patch: str
    language: str | None = None

    model_config = ConfigDict(from_attributes=True)


class PullRequestDiff(BaseModel):
    """Model representing a pull request with its code diffs."""

    pr_number: int
    pr_title: str
    pr_state: str
    pr_created_at: datetime
    pr_updated_at: datetime
    pr_merged_at: datetime | None = None
    pr_author: str
    pr_html_url: str
    total_files_changed: int
    total_additions: int
    total_deletions: int
    files: list[CodeDiffFile]

    model_config = ConfigDict(from_attributes=True)


class PaginatedCodeDiffsResponse(BaseModel):
    """Model representing a paginated response of code diffs."""

    pull_requests: list[PullRequestDiff]
    pagination: dict[str, Any]
    total_count: int
    page: int
    per_page: int
    has_next: bool
    has_previous: bool

    model_config = ConfigDict(from_attributes=True)


class CodeDiffFilters(BaseModel):
    """Model for filtering code diffs."""

    state: str | None = None  # open, closed, all
    author: str | None = None
    file_extension: str | None = None  # .py, .js, etc.
    min_additions: int | None = None
    min_deletions: int | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class PullRequestResponse(BaseModel):
    """Model representing a pull request response."""

    number: int
    title: str
    state: str
    created_at: datetime
    updated_at: datetime
    merged_at: datetime | None = None
    html_url: str
    author: str
    author_avatar_url: str | None = None
    author_html_url: str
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

    model_config = ConfigDict(from_attributes=True)


class CodeDiffResponse(BaseModel):
    """Model representing a code diff response."""

    pr_number: int
    total_files_changed: int
    total_additions: int
    total_deletions: int
    files: list[CodeDiffFile]
    processing_info: dict[str, Any]

    model_config = ConfigDict(from_attributes=True)


class PRComment(BaseModel):
    """Model representing a PR comment."""

    id: int
    body: str | None = None  # Can be None for deleted comments
    user: dict[str, Any]
    created_at: datetime
    updated_at: datetime | None = None
    html_url: str | None = None

    model_config = ConfigDict(from_attributes=True)


class PRReview(BaseModel):
    """Model representing a PR review."""

    id: int
    body: str | None = None
    state: str  # APPROVED, CHANGES_REQUESTED, COMMENTED, DISMISSED, PENDING
    user: dict[str, Any]
    submitted_at: datetime | None = None
    html_url: str | None = None

    model_config = ConfigDict(from_attributes=True)


class DetailedPullRequestResponse(BaseModel):
    """Model representing a detailed pull request with code diffs, comments, and reviews."""

    pr_number: int
    pr_title: str
    pr_state: str
    pr_created_at: datetime
    pr_updated_at: datetime
    pr_merged_at: datetime | None = None
    pr_author: str
    pr_html_url: str
    pr_body: str | None = None
    total_files_changed: int
    total_additions: int
    total_deletions: int
    files: list[CodeDiffFile]
    comments: list[PRComment]
    reviews: list[PRReview]
    commits: list[dict[str, Any]] | None = None

    model_config = ConfigDict(from_attributes=True)


class CommitDiffFile(BaseModel):
    """Model representing a file change in a commit."""

    filename: str
    status: str  # added, removed, modified, renamed
    additions: int
    deletions: int
    changes: int
    patch: str | None = None
    previous_filename: str | None = None

    model_config = ConfigDict(from_attributes=True)


class CommitDiffResponse(BaseModel):
    """Model representing a commit with its code diffs."""

    sha: str
    message: str
    author: dict[str, Any]
    committer: dict[str, Any]
    date: datetime
    html_url: str
    files: list[CommitDiffFile]
    stats: dict[str, Any] | None = None

    model_config = ConfigDict(from_attributes=True)


class DetailedPRsResponse(BaseModel):
    """Model representing the response for detailed PRs endpoint."""

    source_type: str  # "pull_requests" or "commits"
    start_date: datetime
    end_date: datetime
    pull_requests: list[DetailedPullRequestResponse] | None = None
    commits: list[CommitDiffResponse] | None = None
    total_count: int
    processing_info: dict[str, Any] | None = None

    model_config = ConfigDict(from_attributes=True)
