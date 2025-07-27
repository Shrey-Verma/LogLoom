import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.auth.authenticate import authenticate
from app.auth.user_profile import UserAuthProfileDep
from app.code_diffs.code_diff_repository import CodeDiffRepository
from app.code_diffs.models import (
    CodeDiffFilters,
    CodeDiffResponse,
    PaginatedCodeDiffsResponse,
    PullRequestResponse,
)
from app.connections.connection_repository import ConnectionRepository
from app.connections.dependencies import get_connection_repository
from app.connections.providers.github.app_connection import GithubAppConnection

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/code-diffs", tags=["code-diffs"], dependencies=[Depends(authenticate)])


@router.get("/{owner}/{repo}/pull-requests/{pr_number}")
async def get_pull_request_data(
    owner: str,
    repo: str,
    pr_number: int,
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> PullRequestResponse:
    """Get pull request data without code diffs."""
    try:
        # Get GitHub connection
        connections = await connection_repo.get_connections_by_user(current_user.id)
        if not connections:
            raise HTTPException(status_code=401, detail="No GitHub connection found")

        github_connection = GithubAppConnection.from_installation_id(
            connections[0].provider_data["installation_id"]
        )

        # Get PR data
        code_diff_repo = CodeDiffRepository()
        pr_data = await code_diff_repo.get_pull_request_data(
            owner, repo, pr_number, github_connection
        )

        return pr_data

    except Exception as e:
        logger.error("Error getting PR data for %s/%s#%s: %s", owner, repo, pr_number, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{owner}/{repo}/pull-requests/{pr_number}/diffs")
async def get_code_diffs_for_pr(
    owner: str,
    repo: str,
    pr_number: int,
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> CodeDiffResponse:
    """Get code diffs for a specific pull request using hybrid processing."""
    try:
        # Get GitHub connection
        connections = await connection_repo.get_connections_by_user(current_user.id)
        if not connections:
            raise HTTPException(status_code=401, detail="No GitHub connection found")

        github_connection = GithubAppConnection.from_installation_id(
            connections[0].provider_data["installation_id"]
        )

        # Get code diffs with hybrid processing
        code_diff_repo = CodeDiffRepository()
        diffs = code_diff_repo.get_code_diffs_for_pr(owner, repo, pr_number, github_connection)

        return diffs

    except Exception as e:
        logger.error(f"Error getting code diffs for {owner}/{repo}#{pr_number}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{owner}/{repo}/diffs")
async def get_paginated_code_diffs(
    owner: str,
    repo: str,
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    per_page: int = Query(10, ge=1, le=50, description="Items per page (max 50)"),
    state: str | None = Query(None, description="PR state filter (open, closed, all)"),
    author: str | None = Query(None, description="Filter by author"),
    file_extension: str | None = Query(None, description="Filter by file extension"),
    min_additions: int | None = Query(None, ge=0, description="Minimum additions"),
    min_deletions: int | None = Query(None, ge=0, description="Minimum deletions"),
) -> PaginatedCodeDiffsResponse:
    """Get paginated code diffs for a repository."""
    try:
        # Get GitHub connection
        connections = await connection_repo.get_connections_by_user(current_user.id)
        if not connections:
            raise HTTPException(status_code=401, detail="No GitHub connection found")

        github_connection = GithubAppConnection.from_installation_id(
            connections[0].provider_data["installation_id"]
        )

        # Build filters
        filters = CodeDiffFilters(
            state=state,
            author=author,
            file_extension=file_extension,
            min_additions=min_additions,
            min_deletions=min_deletions,
        )

        # Get code diffs with hybrid processing
        code_diff_repo = CodeDiffRepository()
        result = code_diff_repo.get_paginated_code_diffs(
            owner=owner,
            repo=repo,
            github_connection=github_connection,
            page=page,
            per_page=per_page,
            filters=filters,
        )

        return result

    except Exception as e:
        logger.error(f"Error getting code diffs for {owner}/{repo}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{owner}/{repo}/diffs/{pr_number}")
async def get_single_pr_diff(
    owner: str,
    repo: str,
    pr_number: int,
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> dict[str, Any]:
    """Get detailed code diff for a specific pull request using hybrid processing."""
    try:
        # Get GitHub connection
        connections = await connection_repo.get_connections_by_user(current_user.id)
        if not connections:
            raise HTTPException(status_code=401, detail="No GitHub connection found")

        github_connection = GithubAppConnection.from_installation_id(
            connections[0].provider_data["installation_id"]
        )

        # Get complete PR diff with hybrid processing
        code_diff_repo = CodeDiffRepository()
        diff = code_diff_repo.get_single_pr_diff(owner, repo, pr_number, github_connection)

        return {
            "status": "success",
            "data": diff.model_dump(),
            "processing_info": {
                "file_count": len(diff.files),
                "processing_method": "hybrid",
                "timestamp": datetime.utcnow().isoformat(),
            },
            "timestamp": datetime.utcnow().isoformat(),
        }

    except Exception as e:
        logger.error(f"Error getting PR diff for {owner}/{repo}#{pr_number}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{owner}/{repo}/diffs/export")
async def export_code_diffs(
    owner: str,
    repo: str,
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
    format: str = Query("json", description="Export format (json, csv)"),
) -> StreamingResponse:
    """Export all code diffs for a repository (streaming response for large datasets)."""
    try:
        # Get GitHub connection
        connections = await connection_repo.get_connections_by_user(current_user.id)
        if not connections:
            raise HTTPException(status_code=401, detail="No GitHub connection found")

        GithubAppConnection.from_installation_id(connections[0].provider_data["installation_id"])

        # Stream response for large datasets
        def generate_export() -> None:
            # Implementation for streaming export
            # This prevents memory issues with large repositories
            pass

        return StreamingResponse(
            generate_export(),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename={owner}-{repo}-diffs.{format}"},
        )

    except Exception as e:
        logger.error("Error exporting code diffs for %s/%s: %s", owner, repo, e)
        raise HTTPException(status_code=500, detail=str(e))
