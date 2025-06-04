import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse

from app.auth.authenticate import authenticate
from app.auth.user_profile import UserAuthProfileDep
from app.connections.connection_repository import ConnectionRepository
from app.connections.dependencies import get_connection_repository
from app.connections.models import UserConnection
from app.connections.providers.github.app_connection import GithubAppConnection
from app.users.user_model import User
from app.data.json_chunker import SemanticChunk, ChunkType, ChunkMetadata
from app.data.weaviate_client import get_weaviate_client
from settings import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/github/app", tags=["github-app"], dependencies=[Depends(authenticate)])


@router.get("/install-url")
async def get_github_app_install_url() -> dict[str, str]:
    """Get the GitHub App installation URL."""
    if not settings.github_app_id:
        raise HTTPException(status_code=500, detail="GitHub App ID not configured")

    if not settings.github_app_name:
        raise HTTPException(status_code=500, detail="GitHub App name not configured")

    # Correct GitHub App installation URL for new installations
    # This will redirect to your setup URL after installation
    install_url = f"https://github.com/apps/{settings.github_app_name}/installations/new"

    return {"installUrl": install_url}


async def _get_default_installation_id(
    connection_repo: ConnectionRepository, current_user: User
) -> UserConnection:
    """Get the default GitHub App installation ID."""
    connections = await connection_repo.get_connections_by_user(current_user.id)
    if not connections:
        raise HTTPException(status_code=401, detail="No GitHub App installation configured")

    return connections[0]


@router.get("/repositories")
async def get_github_app_repositories(
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> dict[str, Any]:
    """Get repositories for the default GitHub App installation."""
    try:
        connection = await _get_default_installation_id(connection_repo, current_user)

        github_connection = GithubAppConnection.from_installation_id(
            connection.provider_data["installation_id"]
        )
        repositories = github_connection.list_repositories()

        return {
            "repositories": [repo.model_dump() for repo in repositories],
            "installation_id": connection.provider_data["installation_id"],
            "total_count": len(repositories),
        }
    except Exception as e:
        logger.error("Error getting repositories for default installation: %s", e)
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/installations")
async def list_github_app_installations(
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> dict[str, Any]:
    """List all GitHub App installations."""
    try:
        connection = await _get_default_installation_id(connection_repo, current_user)
        # This requires App-level authentication (JWT)
        connection = GithubAppConnection.get_installation_access_token(
            connection.provider_data["installation_id"]
        )
        installations = connection.get_app_installations()
        return {"installations": installations}
    except Exception as e:
        logger.error("Error listing installations: %s", e)
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/installation/{installation_id}/repositories")
async def get_installation_repositories(installation_id: str) -> dict[str, Any]:
    """Get repositories for a specific installation."""
    try:
        connection = GithubAppConnection.from_installation_id(installation_id)
        repositories = connection.list_repositories()
        return {
            "repositories": [repo.model_dump() for repo in repositories],
            "installation_id": installation_id,
        }
    except Exception as e:
        logger.error("Error getting repositories for installation %s: %s", installation_id, e)
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/installation/{installation_id}/health")
async def check_installation_health(installation_id: str) -> dict[str, Any]:
    """Check the health of a GitHub App installation."""
    try:
        connection = GithubAppConnection.from_installation_id(installation_id)
        health = connection.check_connection_health()
        return {
            "installation_id": installation_id,
            "healthy": health.healthy,
            "error": health.error,
        }
    except Exception as e:
        logger.error("Error checking health for installation %s: %s", installation_id, e)
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/repositories/{owner}/{repo}/details")
async def get_repository_details(
    current_user: UserAuthProfileDep,
    owner: str,
    repo: str,
    installation_id: str | None = None,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> dict[str, Any]:
    """Get detailed information about a specific repository including pull request statistics."""
    try:
        # Use provided installation_id or fall back to default from settings
        inst_id = (
            installation_id
            or (await _get_default_installation_id(connection_repo, current_user)).provider_data[
                "installation_id"
            ]
        )
        if not inst_id:
            raise HTTPException(status_code=401, detail="No GitHub App installation configured")

        connection = GithubAppConnection.from_installation_id(inst_id)

        # Get repository details
        repository = connection.get_repository(owner, repo)

        # Get pull requests for statistics
        pull_requests = connection.list_pull_requests(owner, repo)

        # Calculate statistics
        total_prs = len(pull_requests)
        open_prs = len([pr for pr in pull_requests if pr.state == "open"])
        closed_prs = len([pr for pr in pull_requests if pr.state == "closed" and not pr.merged_at])
        merged_prs = len([pr for pr in pull_requests if pr.merged_at])

        # Recent PRs (last 30 days)
        thirty_days_ago = datetime.now(UTC) - timedelta(days=30)
        recent_prs_30_days = len([pr for pr in pull_requests if pr.created_at > thirty_days_ago])

        # Calculate totals
        total_comments = sum(pr.comments for pr in pull_requests)
        total_additions = sum(pr.additions for pr in pull_requests)
        total_deletions = sum(pr.deletions for pr in pull_requests)

        # Get recent PRs (last 10)
        recent_prs = sorted(pull_requests, key=lambda x: x.created_at, reverse=True)[:10]

        return {
            "repository": repository.model_dump(),
            "statistics": {
                "total_prs": total_prs,
                "open_prs": open_prs,
                "closed_prs": closed_prs,
                "merged_prs": merged_prs,
                "recent_prs_30_days": recent_prs_30_days,
                "total_comments": total_comments,
                "total_additions": total_additions,
                "total_deletions": total_deletions,
            },
            "recent_prs": [pr.model_dump() for pr in recent_prs],
        }
    except Exception as e:
        logger.error("Error getting repository details for %s/%s: %s", owner, repo, e)
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/installation/{installation_id}/repositories/{owner}/{repo}/details")
async def get_installation_repository_details(
    installation_id: str,
    owner: str,
    repo: str,
) -> dict[str, Any]:
    """Get detailed information about a specific repository for a specific installation."""
    try:
        if not installation_id:
            raise HTTPException(status_code=400, detail="Installation ID is required")
            
        connection = GithubAppConnection.from_installation_id(installation_id)

        # Get repository details
        repository = connection.get_repository(owner, repo)

        # Get pull requests for statistics
        pull_requests = connection.list_pull_requests(owner, repo)

        # Calculate statistics
        total_prs = len(pull_requests)
        open_prs = len([pr for pr in pull_requests if pr.state == "open"])
        closed_prs = len([pr for pr in pull_requests if pr.state == "closed" and not pr.merged_at])
        merged_prs = len([pr for pr in pull_requests if pr.merged_at])

        # Recent PRs (last 30 days)
        thirty_days_ago = datetime.now(UTC) - timedelta(days=30)
        recent_prs_30_days = len([pr for pr in pull_requests if pr.created_at > thirty_days_ago])

        # Calculate totals
        total_comments = sum(pr.comments for pr in pull_requests)
        total_additions = sum(pr.additions for pr in pull_requests)
        total_deletions = sum(pr.deletions for pr in pull_requests)

        # Get recent PRs (last 10)
        recent_prs = sorted(pull_requests, key=lambda x: x.created_at, reverse=True)[:10]

        return {
            "repository": repository.model_dump(),
            "statistics": {
                "total_prs": total_prs,
                "open_prs": open_prs,
                "closed_prs": closed_prs,
                "merged_prs": merged_prs,
                "recent_prs_30_days": recent_prs_30_days,
                "total_comments": total_comments,
                "total_additions": total_additions,
                "total_deletions": total_deletions,
            },
            "recent_prs": [pr.model_dump() for pr in recent_prs],
            "installation_id": installation_id,
        }
    except Exception as e:
        logger.error(
            "Error getting repository details for %s/%s (installation %s): %s",
            owner,
            repo,
            installation_id,
            e,
        )
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/repositories/{owner}/{repo}/prs/detailed")
async def get_detailed_prs_for_period(
    current_user: UserAuthProfileDep,
    owner: str,
    repo: str,
    start_date: str,
    end_date: str,
    installation_id: str | None = None,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> dict[str, Any]:
    """Get detailed PR information including diffs for a specific date range."""
    try:
        logger.info("Starting detailed PR fetch for %s/%s from %s to %s", owner, repo, start_date, end_date)
        
        connection = await _get_default_installation_id(connection_repo, current_user)

        inst_id = installation_id or connection.provider_data["installation_id"]
        if not inst_id:
            raise HTTPException(status_code=401, detail="No GitHub App installation configured")

        connection = GithubAppConnection.from_installation_id(inst_id)

        # Parse date range
        try:
            start_dt = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            end_dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid date format: {e}") from e

        logger.info("Fetching all pull requests for %s/%s", owner, repo)
        # Get all pull requests with timeout protection
        try:
            all_prs = connection.list_pull_requests(owner, repo, state="all")
            logger.info("Found %d total PRs", len(all_prs))
        except Exception as e:
            logger.error("Error fetching PRs list: %s", e)
            raise HTTPException(status_code=500, detail=f"Error fetching pull requests: {e}") from e

        # Filter PRs by date range (PRs created OR updated OR merged in this period)
        filtered_prs = []
        for pr in all_prs:
            pr_in_range = False

            # Check if PR was created, updated, or merged in this period
            if (
                start_dt <= pr.created_at <= end_dt
                or start_dt <= pr.updated_at <= end_dt
                or (pr.merged_at and start_dt <= pr.merged_at <= end_dt)
            ):
                pr_in_range = True

            if pr_in_range:
                filtered_prs.append(pr)

        filtered_prs = sorted(filtered_prs, key=lambda x: x.updated_at, reverse=True)[:MAX_DETAILED_PRS]

        # Get detailed information for each PR including files and diffs
        detailed_prs = []
        successful_pr_count = 0
        failed_pr_count = 0
        
        for i, pr in enumerate(filtered_prs):
            try:
                logger.info("Processing PR #%d (%d/%d)", pr.number, i+1, len(filtered_prs))
                
                # Add timeout protection for individual PR processing
                files_raw = []
                comments_raw = []
                
                try:
                    # Limit file fetching to prevent large diffs from timing out
                    files_raw = connection.get_pull_request_files(owner, repo, pr.number)
                    if len(files_raw) > 50:  # Limit to 50 files max
                        logger.warning("PR #%d has %d files, limiting to 50", pr.number, len(files_raw))
                        files_raw = files_raw[:50]
                except Exception as e:
                    logger.warning("Error fetching files for PR #%d: %s", pr.number, e)
                    files_raw = []

                try:
                    # Limit comments to prevent timeout
                    comments_raw = connection.get_pull_request_comments(owner, repo, pr.number)
                    if len(comments_raw) > 20:  # Limit to 20 comments max
                        logger.warning("PR #%d has %d comments, limiting to 20", pr.number, len(comments_raw))
                        comments_raw = comments_raw[:20]
                except Exception as e:
                    logger.warning("Error fetching comments for PR #%d: %s", pr.number, e)
                    comments_raw = []

                # Process files and get diff information
                files_info = []
                for file in files_raw:
                    file_info = {
                        "filename": file.get("filename"),
                        "status": file.get("status"),  # added, modified, removed, renamed
                        "additions": file.get("additions", 0),
                        "deletions": file.get("deletions", 0),
                        "changes": file.get("changes", 0),
                        "patch": file.get("patch", "")[:2000]
                        if file.get("patch")
                        else "",
                    }
                    files_info.append(file_info)

                # Process comments
                pr_comments = []
                for comment in comments_raw[:10]:  # Limit to 10 comments
                    comment_info = {
                        "user": comment.get("user", {}).get("login", ""),
                        "body": comment.get("body", "")[:500],  # Limit comment length
                        "created_at": comment.get("created_at", ""),
                        "path": comment.get("path", ""),
                        "line": comment.get("line"),
                    }
                    pr_comments.append(comment_info)

                detailed_pr = {
                    "number": pr.number,
                    "title": pr.title,
                    "body": pr.body[:1000] if pr.body else "",  # Limit body length
                    "state": pr.state,
                    "created_at": pr.created_at.isoformat(),
                    "updated_at": pr.updated_at.isoformat(),
                    "merged_at": pr.merged_at.isoformat() if pr.merged_at else None,
                    "author": pr.user.login,
                    "html_url": pr.html_url,
                    "comments_count": pr.comments,
                    "review_comments": pr.review_comments,
                    "commits": pr.commits,
                    "additions": pr.additions,
                    "deletions": pr.deletions,
                    "changed_files": pr.changed_files,
                    "merged": pr.merged,
                    "draft": pr.draft,
                    "files": files_info,
                    "comments": pr_comments,
                }
                detailed_prs.append(detailed_pr)
                successful_pr_count += 1

            except Exception as e:
                failed_pr_count += 1
                logger.warning("Error getting detailed info for PR #%s: %s", pr.number, e)
                # Add basic PR info even if detailed fetch fails
                basic_pr = {
                    "number": pr.number,
                    "title": pr.title,
                    "body": pr.body[:1000] if pr.body else "",
                    "state": pr.state,
                    "created_at": pr.created_at.isoformat(),
                    "updated_at": pr.updated_at.isoformat(),
                    "merged_at": pr.merged_at.isoformat() if pr.merged_at else None,
                    "author": pr.user.login,
                    "html_url": pr.html_url,
                    "comments_count": pr.comments,
                    "review_comments": pr.review_comments,
                    "commits": pr.commits,
                    "additions": pr.additions,
                    "deletions": pr.deletions,
                    "changed_files": pr.changed_files,
                    "merged": pr.merged,
                    "draft": pr.draft,
                    "files": [],
                    "comments": [],
                    "error": f"Could not fetch detailed info: {e!s}",
                }
                detailed_prs.append(basic_pr)

        # Calculate period statistics
        period_stats = {
            "total_prs": len(detailed_prs),
            "open_prs": len([pr for pr in detailed_prs if pr["state"] == "open"]),
            "merged_prs": len([pr for pr in detailed_prs if pr.get("merged_at")]),
            "closed_prs": len(
                [pr for pr in detailed_prs if pr["state"] == "closed" and not pr.get("merged_at")]
            ),
            "draft_prs": len([pr for pr in detailed_prs if pr.get("draft", False)]),
            "total_additions": sum(pr.get("additions", 0) for pr in detailed_prs),
            "total_deletions": sum(pr.get("deletions", 0) for pr in detailed_prs),
            "total_files_changed": sum(pr.get("changed_files", 0) for pr in detailed_prs),
            "total_comments": sum(pr.get("comments_count", 0) for pr in detailed_prs),
            "total_review_comments": sum(pr.get("review_comments", 0) for pr in detailed_prs),
            "date_range": {
                "start": start_date,
                "end": end_date,
            },
            "processing_info": {
                "total_prs_in_period": len(filtered_prs),
                "detailed_prs_processed": len(detailed_prs),
                "successful_fetches": successful_pr_count,
                "failed_fetches": failed_pr_count,
                "limited_due_to_count": len(filtered_prs)
            }
        }

        logger.info("Returning detailed PR data for %s/%s", owner, repo)
        return {
            "repository": {"owner": owner, "name": repo, "full_name": f"{owner}/{repo}"},
            "period_statistics": period_stats,
            "pull_requests": detailed_prs,
            "total_prs_found": len(detailed_prs),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting detailed PRs for %s/%s: %s", owner, repo, e)
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/repositories/{owner}/{repo}/commits/detailed")
async def get_detailed_commits_for_period(
    current_user: UserAuthProfileDep,
    owner: str,
    repo: str,
    start_date: str,
    end_date: str,
    installation_id: str | None = None,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> dict[str, Any]:
    """Get detailed commit information including diffs for a specific date range."""
    try:
        connection = await _get_default_installation_id(connection_repo, current_user)

        inst_id = installation_id or connection.provider_data["installation_id"]
        if not inst_id:
            raise HTTPException(status_code=401, detail="No GitHub App installation configured")

        connection = GithubAppConnection.from_installation_id(inst_id)

        # Parse date range
        try:
            start_dt = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            end_dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid date format: {e}") from e

        # Get repository details to get default branch
        try:
            repository = connection.get_repository(owner, repo)
            default_branch = repository.default_branch
            logger.info("Using default branch: %s", default_branch)
        except Exception as e:
            logger.error("Error fetching repository details: %s", e)
            raise HTTPException(status_code=500, detail=f"Error fetching repository: {e}") from e

        # Get commits for the date range
        try:
            commits_raw = connection.get_commits_by_date_range(
                owner, repo, default_branch, start_dt.isoformat(), end_dt.isoformat()
            )
            logger.info("Found %d commits in date range", len(commits_raw))
        except Exception as e:
            logger.error("Error fetching commits: %s", e)
            raise HTTPException(status_code=500, detail=f"Error fetching commits: {e}") from e

        # PERFORMANCE OPTIMIZATION: Limit commits to prevent timeouts
        MAX_DETAILED_COMMITS = 30  # Reduced from 50 to prevent timeouts
        if len(commits_raw) > MAX_DETAILED_COMMITS:
            logger.warning("Too many commits (%d), limiting to %d most recent", len(commits_raw), MAX_DETAILED_COMMITS)
            commits_raw = commits_raw[:MAX_DETAILED_COMMITS]

        # Get detailed information for each commit including files and diffs
        detailed_commits = []
        total_additions = 0
        total_deletions = 0
        total_files_changed = 0
        authors = set()
        successful_commit_count = 0
        failed_commit_count = 0

        for i, commit in enumerate(commits_raw):
            try:
                commit_sha = commit.get("sha", "")
                logger.info("Processing commit %s (%d/%d)", commit_sha[:8], i+1, len(commits_raw))
                
                # Add timeout protection for individual commit processing
                try:
                    commit_details = connection.get_commit_diff_summary(owner, repo, commit_sha)
                except Exception as e:
                    logger.warning("Error fetching details for commit %s: %s", commit_sha[:8], e)
                    # Create basic commit info if detailed fetch fails
                    commit_details = {
                        "message": commit.get("commit", {}).get("message", ""),
                        "author": commit.get("commit", {}).get("author", {}),
                        "committer": commit.get("commit", {}).get("committer", {}),
                        "stats": {"additions": 0, "deletions": 0},
                        "files": []
                    }

                # Extract commit data
                commit_author = commit_details.get("author", {}).get("name", "")
                if commit_author:
                    authors.add(commit_author)

                # Calculate stats
                stats = commit_details.get("stats", {})
                additions = stats.get("additions", 0)
                deletions = stats.get("deletions", 0)
                files_data = commit_details.get("files", [])
                
                # Limit files to prevent huge payloads
                if len(files_data) > 20:
                    logger.warning("Commit %s has %d files, limiting to 20", commit_sha[:8], len(files_data))
                    files_data = files_data[:20]
                
                files_changed = len(files_data)

                total_additions += additions
                total_deletions += deletions
                total_files_changed += files_changed

                detailed_commit = {
                    "sha": commit_sha,
                    "message": commit_details.get("message", "")[:500],  # Limit message length
                    "author": {
                        "name": commit_details.get("author", {}).get("name", ""),
                        "email": commit_details.get("author", {}).get("email", ""),
                        "date": commit_details.get("author", {}).get("date", ""),
                    },
                    "committer": {
                        "name": commit_details.get("committer", {}).get("name", ""),
                        "email": commit_details.get("committer", {}).get("email", ""),
                        "date": commit_details.get("committer", {}).get("date", ""),
                    },
                    "url": commit.get("html_url", ""),
                    "additions": additions,
                    "deletions": deletions,
                    "files_changed": files_changed,
                    "files": files_data,  # Already limited above
                    "stats": stats,
                }
                detailed_commits.append(detailed_commit)
                successful_commit_count += 1

            except Exception as e:
                failed_commit_count += 1
                logger.warning(
                    "Error getting detailed info for commit %s: %s", commit.get("sha", "unknown")[:8], e
                )
                # Add basic commit info even if detailed fetch fails
                basic_commit = {
                    "sha": commit.get("sha", ""),
                    "message": commit.get("commit", {}).get("message", "")[:500],
                    "author": {
                        "name": commit.get("commit", {}).get("author", {}).get("name", ""),
                        "email": commit.get("commit", {}).get("author", {}).get("email", ""),
                        "date": commit.get("commit", {}).get("author", {}).get("date", ""),
                    },
                    "committer": {
                        "name": commit.get("commit", {}).get("committer", {}).get("name", ""),
                        "email": commit.get("commit", {}).get("committer", {}).get("email", ""),
                        "date": commit.get("commit", {}).get("committer", {}).get("date", ""),
                    },
                    "url": commit.get("html_url", ""),
                    "additions": 0,
                    "deletions": 0,
                    "files_changed": 0,
                    "files": [],
                    "stats": {},
                    "error": f"Could not fetch detailed info: {e!s}",
                }
                detailed_commits.append(basic_commit)

        logger.info("Completed commit processing: %d successful, %d failed", successful_commit_count, failed_commit_count)

        # Calculate period statistics
        period_stats = {
            "total_commits": len(detailed_commits),
            "total_additions": total_additions,
            "total_deletions": total_deletions,
            "total_files_changed": total_files_changed,
            "unique_authors": len(authors),
            "authors": list(authors),
            "date_range": {
                "start": start_date,
                "end": end_date,
            },
            "processing_info": {
                "total_commits_in_period": len(commits_raw),
                "detailed_commits_processed": len(detailed_commits),
                "successful_fetches": successful_commit_count,
                "failed_fetches": failed_commit_count,
                "limited_due_to_count": len(commits_raw) > MAX_DETAILED_COMMITS
            }
        }

        logger.info("Returning detailed commit data for %s/%s", owner, repo)
        return {
            "repository": {"owner": owner, "name": repo, "full_name": f"{owner}/{repo}"},
            "period_statistics": period_stats,
            "commits": detailed_commits,
            "total_commits_found": len(detailed_commits),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting detailed commits for %s/%s: %s", owner, repo, e)
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/repositories/{owner}/{repo}/readme/process")
async def process_repository_readme(
    owner: str, repo: str, installation_id: str | None = None
) -> dict[str, Any]:
    """
    Capture README file, chunk it, embed it, and store it in vector database.
    This README context will be available for all future prompts related to this project.
    """
    try:
        logger.info("🚀 Starting README processing for repository: %s/%s", owner, repo)
        
        # Use provided installation_id or fall back to default from settings
        inst_id = installation_id or settings.github_app_installation_id
        if not inst_id:
            logger.error("❌ No GitHub App installation configured")
            raise HTTPException(status_code=401, detail="No GitHub App installation configured")

        logger.info("🔑 Using GitHub App installation ID: %s", inst_id)
        connection = GithubAppConnection.from_installation_id(inst_id)
        logger.info("✅ GitHub App connection established successfully")

        # Get README content
        logger.info("📄 Fetching README content from GitHub API...")
        try:
            readme_data = connection.get_repository_readme(owner, repo)
            logger.info("✅ README fetched successfully:")
            logger.info("   📝 File: %s", readme_data.get("name"))
            logger.info("   📏 Size: %s bytes", readme_data.get("size"))
            logger.info("   🔗 HTML URL: %s", readme_data.get("html_url"))
            logger.info("   📊 Content length: %s characters", len(readme_data.get("content", "")))
        except ValueError as e:
            if "404" in str(e):
                logger.error("❌ README file not found for repository %s/%s", owner, repo)
                raise HTTPException(status_code=404, detail="README file not found for this repository")
            logger.error("❌ Error fetching README: %s", e)
            raise HTTPException(status_code=500, detail=f"Error fetching README: {e}")

        # Get repository details for additional context
        logger.info("🏛️ Fetching repository details...")
        repository = connection.get_repository(owner, repo)
        logger.info("✅ Repository details fetched:")
        logger.info("   🏷️ Name: %s", repository.name)
        logger.info("   📝 Description: %s", repository.description)
        logger.info("   🌿 Default branch: %s", repository.default_branch)

        # Create metadata for the README chunks
        current_time = datetime.now(UTC)
        logger.info("⏰ Processing timestamps:")
        logger.info("   🕐 Current time (UTC): %s", current_time.isoformat())
        logger.info("   📅 Week ID: %s", f"{current_time.year}-W{current_time.isocalendar()[1]}")
        logger.info("   📊 Period start: %s", current_time.isoformat())
        logger.info("   📊 Period end: %s", current_time.isoformat())
        logger.info("   🔍 These dates will be passed to LLM context for: %s/%s", owner, repo)
        
        chunk_metadata = ChunkMetadata(
            chunk_id=f"{owner}_{repo}_readme_metadata",
            repository_owner=owner,
            repository_name=repo,
            repository_full_name=f"{owner}/{repo}",
            created_at=current_time,
            period_start=current_time.isoformat(),
            period_end=current_time.isoformat(),
            week_id=f"{current_time.year}-W{current_time.isocalendar()[1]}",
            chunk_type=ChunkType.REPOSITORY_INFO,
            file_path=readme_data.get("path", "README.md"),
            author="repository",
            priority=5  # High priority for README content
        )

        # Chunk the README content
        readme_content = readme_data.get("content", "")
        if not readme_content.strip():
            logger.error("❌ README file is empty for %s/%s", owner, repo)
            raise HTTPException(status_code=400, detail="README file is empty")

        logger.info("🔄 Starting README content chunking process...")
        logger.info("   📏 Total content length: %s characters", len(readme_content))

        # Split README into manageable chunks (max 2000 chars each with overlap)
        max_chunk_size = 2000
        overlap_size = 200
        chunks = []
        
        logger.info("⚙️ Chunking configuration:")
        logger.info("   📏 Max chunk size: %s characters", max_chunk_size)
        logger.info("   🔄 Overlap size: %s characters", overlap_size)
        
        # Split by paragraphs and then by size
        paragraphs = readme_content.split('\n\n')
        logger.info("   📄 Split into %s paragraphs", len(paragraphs))
        
        current_chunk = ""
        chunk_index = 0
        
        for i, paragraph in enumerate(paragraphs):
            logger.debug("   🔄 Processing paragraph %s/%s (length: %s)", i+1, len(paragraphs), len(paragraph))
            
            if len(current_chunk) + len(paragraph) + 2 <= max_chunk_size:
                if current_chunk:
                    current_chunk += '\n\n' + paragraph
                else:
                    current_chunk = paragraph
                logger.debug("     ➕ Added to current chunk (new size: %s)", len(current_chunk))
            else:
                if current_chunk:
                    # Create chunk
                    chunk_id = f"{owner}_{repo}_readme_chunk_{chunk_index}"
                    logger.info("   📦 Creating chunk %s: %s", chunk_index + 1, chunk_id)
                    logger.info("     📏 Chunk size: %s characters", len(current_chunk))
                    logger.info("     🔍 Has code: %s", any(keyword in current_chunk.lower() for keyword in ['```', 'code', 'function', 'class', 'import']))
                    logger.info("     ⏰ Chunk timestamp for LLM: %s", current_time.isoformat())
                    
                    chunk = SemanticChunk(
                        content=current_chunk.strip(),
                        metadata=ChunkMetadata(
                            chunk_id=chunk_id,
                            repository_owner=owner,
                            repository_name=repo,
                            repository_full_name=f"{owner}/{repo}",
                            created_at=current_time,
                            period_start=current_time.isoformat(),
                            period_end=current_time.isoformat(),
                            week_id=f"{current_time.year}-W{current_time.isocalendar()[1]}",
                            chunk_type=ChunkType.REPOSITORY_INFO,
                            file_path=readme_data.get("path", "README.md"),
                            author="repository",
                            chunk_size=len(current_chunk),
                            chunk_index=chunk_index,
                            total_chunks=0,  # Will be updated later
                            has_code=any(keyword in current_chunk.lower() for keyword in ['```', 'code', 'function', 'class', 'import']),
                            priority=5,
                            tags=["readme", "documentation", f"repo:{owner}/{repo}"]
                        )
                    )
                    chunks.append(chunk)
                    chunk_index += 1
                    
                    # Start new chunk with overlap
                    overlap_start = max(0, len(current_chunk) - overlap_size)
                    overlap_text = current_chunk[overlap_start:]
                    current_chunk = overlap_text + '\n\n' + paragraph
                    logger.debug("     🔄 Started new chunk with overlap (size: %s)", len(current_chunk))
                else:
                    current_chunk = paragraph
                    logger.debug("     🆕 Started new chunk with paragraph")
        
        # Add the last chunk
        if current_chunk.strip():
            chunk_id = f"{owner}_{repo}_readme_chunk_{chunk_index}"
            logger.info("   📦 Creating final chunk %s: %s", chunk_index + 1, chunk_id)
            logger.info("     📏 Final chunk size: %s characters", len(current_chunk))
            logger.info("     🔍 Has code: %s", any(keyword in current_chunk.lower() for keyword in ['```', 'code', 'function', 'class', 'import']))
            logger.info("     ⏰ Final chunk timestamp for LLM: %s", current_time.isoformat())
            
            chunk = SemanticChunk(
                content=current_chunk.strip(),
                metadata=ChunkMetadata(
                    chunk_id=chunk_id,
                    repository_owner=owner,
                    repository_name=repo,
                    repository_full_name=f"{owner}/{repo}",
                    created_at=current_time,
                    period_start=current_time.isoformat(),
                    period_end=current_time.isoformat(),
                    week_id=f"{current_time.year}-W{current_time.isocalendar()[1]}",
                    chunk_type=ChunkType.REPOSITORY_INFO,
                    file_path=readme_data.get("path", "README.md"),
                    author="repository",
                    chunk_size=len(current_chunk),
                    chunk_index=chunk_index,
                    total_chunks=0,
                    has_code=any(keyword in current_chunk.lower() for keyword in ['```', 'code', 'function', 'class', 'import']),
                    priority=5,
                    tags=["readme", "documentation", f"repo:{owner}/{repo}"]
                )
            )
            chunks.append(chunk)
            chunk_index += 1

        # Update total_chunks for all chunks
        total_chunks = len(chunks)
        logger.info("✅ Chunking completed:")
        logger.info("   📊 Total chunks created: %s", total_chunks)
        
        for chunk in chunks:
            chunk.metadata.total_chunks = total_chunks

        # Log chunk analysis
        code_chunks = sum(1 for chunk in chunks if chunk.metadata.has_code)
        text_chunks = total_chunks - code_chunks
        avg_size = sum(len(chunk.content) for chunk in chunks) // total_chunks if chunks else 0
        
        logger.info("   📈 Chunk analysis:")
        logger.info("     📝 Code chunks: %s", code_chunks)
        logger.info("     📄 Text chunks: %s", text_chunks)
        logger.info("     📏 Average chunk size: %s characters", avg_size)
        logger.info("     🕐 All chunks use timestamp: %s (will be available to LLM)", current_time.isoformat())

        if not chunks:
            logger.error("❌ Could not create chunks from README content for %s/%s", owner, repo)
            raise HTTPException(status_code=400, detail="Could not create chunks from README content")

        # Store chunks in vector database
        logger.info("🗄️ Storing chunks in vector database...")
        try:
            weaviate_client = get_weaviate_client()
            logger.info("✅ Weaviate client initialized successfully")
            
            logger.info("🔄 Starting vector storage process for %s chunks...", len(chunks))
            store_result = weaviate_client.store_chunks(chunks)
            
            logger.info("📊 Vector storage results:")
            logger.info("   ✅ Status: %s", store_result.get("status"))
            logger.info("   📦 Total chunks processed: %s", store_result.get("total_chunks"))
            logger.info("   ✅ Successfully stored: %s", store_result.get("stored_count"))
            logger.info("   ❌ Failed to store: %s", store_result.get("failed_count"))
            logger.info("   ⏰ Storage timestamp: %s", store_result.get("timestamp"))
            
            if store_result["status"] != "success":
                logger.error("❌ Vector storage failed: %s", store_result.get('error'))
                raise HTTPException(status_code=500, detail=f"Failed to store chunks: {store_result.get('error')}")
                
        except Exception as e:
            logger.error("❌ Error storing README chunks in vector database for %s/%s: %s", owner, repo, e)
            raise HTTPException(status_code=500, detail=f"Vector database error: {e}")

        # Create summary response
        logger.info("📋 Preparing response summary...")
        response_data = {
            "status": "success",
            "repository": {
                "owner": owner,
                "name": repo,
                "full_name": f"{owner}/{repo}",
                "description": repository.description,
                "html_url": repository.html_url
            },
            "readme": {
                "name": readme_data.get("name"),
                "path": readme_data.get("path"),
                "size": readme_data.get("size"),
                "html_url": readme_data.get("html_url"),
                "content_length": len(readme_content)
            },
            "processing": {
                "chunks_created": total_chunks,
                "chunks_stored": store_result.get("stored_count", 0),
                "chunks_failed": store_result.get("failed_count", 0),
                "total_characters": len(readme_content),
                "processing_timestamp": current_time.isoformat(),
                "llm_context_dates": {
                    "created_at": current_time.isoformat(),
                    "period_start": current_time.isoformat(),
                    "period_end": current_time.isoformat(),
                    "week_id": f"{current_time.year}-W{current_time.isocalendar()[1]}"
                }
            },
            "vector_storage": store_result,
            "message": f"README processed and stored as {total_chunks} chunks. This context is now available for all prompts related to {owner}/{repo}."
        }

        logger.info("🎉 README processing completed successfully for %s/%s!", owner, repo)
        logger.info("📊 Final summary:")
        logger.info("   📦 Chunks created and stored: %s/%s", store_result.get("stored_count", 0), total_chunks)
        logger.info("   📝 Total content processed: %s characters", len(readme_content))
        logger.info("   🔍 Context now available for LLM queries about %s/%s", owner, repo)
        logger.info("   ⏰ LLM will receive these timestamps:")
        logger.info("     📅 Created: %s", current_time.isoformat())
        logger.info("     📅 Period: %s to %s", current_time.isoformat(), current_time.isoformat())
        logger.info("     📅 Week: %s", f"{current_time.year}-W{current_time.isocalendar()[1]}")
        
        return response_data

    except HTTPException:
        raise
    except Exception as e:
        logger.error("❌ Unexpected error processing README for %s/%s: %s", owner, repo, e)
        logger.error("   🔍 Error type: %s", type(e).__name__)
        logger.error("   📋 Error details: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e)) from e


async def handle_installation_event(event_data: dict[str, Any]) -> dict[str, Any]:
    """Handle GitHub App installation events."""
    action = event_data.get("action")
    installation = event_data.get("installation", {})
    installation_id = installation.get("id")

    logger.info("Installation %s: %s", action, installation_id)

    if action == "created":
        # App was installed
        logger.info("GitHub App installed with ID: %s", installation_id)
        # You can store this installation_id in your database here

    elif action == "deleted":
        # App was uninstalled
        logger.info("GitHub App uninstalled with ID: %s", installation_id)
        # You can remove this installation_id from your database here

    return {"status": "processed", "action": action, "installation_id": installation_id}


async def handle_installation_repositories_event(event_data: dict[str, Any]) -> dict[str, Any]:
    """Handle repository addition/removal events."""
    action = event_data.get("action")
    installation_id = event_data.get("installation", {}).get("id")

    logger.info("Installation repositories %s: %s", action, installation_id)

    return {"status": "processed", "action": action, "installation_id": installation_id}


async def handle_push_event(event_data: dict[str, Any]) -> dict[str, Any]:
    """Handle push events."""
    repository = event_data.get("repository", {})
    repo_name = repository.get("full_name")

    logger.info("Push event for repository: %s", repo_name)

    return {"status": "processed", "event_type": "push", "repository": repo_name}


async def handle_pull_request_event(event_data: dict[str, Any]) -> dict[str, Any]:
    """Handle pull request events."""
    action = event_data.get("action")
    pull_request = event_data.get("pull_request", {})
    pr_number = pull_request.get("number")
    repository = event_data.get("repository", {})
    repo_name = repository.get("full_name")

    logger.info("Pull request %s for PR #%s in %s", action, pr_number, repo_name)

    return {
        "status": "processed",
        "event_type": "pull_request",
        "action": action,
        "pr_number": pr_number,
        "repository": repo_name,
    }


@router.get("/setup")
async def github_app_setup_callback(
    installation_id: str | None = None, setup_action: str | None = None, state: str | None = None
) -> RedirectResponse:
    """Handle GitHub App setup callback after installation."""
    try:
        if not installation_id:
            raise HTTPException(status_code=400, detail="Installation ID is required")

        # Verify the installation exists and is accessible
        connection = GithubAppConnection.from_installation_id(installation_id)
        health = connection.check_connection_health()

        if not health.healthy:
            logger.error(
                "GitHub App installation %s is not healthy: %s",
                installation_id,
                health.error,
            )
            raise HTTPException(status_code=400, detail="GitHub App installation is not accessible")

        # Store the installation_id in your database here if needed
        # For now, we'll redirect to the frontend projects page

        # Construct the frontend redirect URL - support both development and production
        frontend_base_url = "http://localhost:3000"  # You might want to make this configurable
        frontend_redirect_url = (
            f"{frontend_base_url}/en/github/projects?installation_id={installation_id}"
        )

        if state:
            frontend_redirect_url += f"&state={state}"

        # Return a redirect response to the frontend
        return RedirectResponse(url=frontend_redirect_url, status_code=302)

    except Exception as e:
        logger.error("Error in setup callback: %s", e)
        # Redirect to GitHub setup page on error
        return RedirectResponse(url="http://localhost:3000/en/github", status_code=302)
