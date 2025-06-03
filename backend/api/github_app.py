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
    installation_id: str, owner: str, repo: str
) -> dict[str, Any]:
    """Get detailed information about a specific repository for a specific installation."""
    try:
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

        # REMOVE THE SAME BROKEN CODE HERE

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

        # Get all pull requests
        all_prs = connection.list_pull_requests(owner, repo, state="all")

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

        # Get detailed information for each PR including files and diffs
        detailed_prs = []
        for pr in filtered_prs:
            try:
                # Use existing connection methods (now properly fixed)
                files_raw = connection.get_pull_request_files(owner, repo, pr.number)
                comments_raw = connection.get_pull_request_comments(owner, repo, pr.number)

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
                        else "",  # Limit patch size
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

            except Exception as e:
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
        }

        return {
            "repository": {"owner": owner, "name": repo, "full_name": f"{owner}/{repo}"},
            "period_statistics": period_stats,
            "pull_requests": detailed_prs,
            "total_prs_found": len(detailed_prs),
        }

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
        repository = connection.get_repository(owner, repo)
        default_branch = repository.default_branch

        # Get commits for the date range
        commits_raw = connection.get_commits_by_date_range(
            owner, repo, default_branch, start_dt.isoformat(), end_dt.isoformat()
        )

        # Get detailed information for each commit including files and diffs
        detailed_commits = []
        total_additions = 0
        total_deletions = 0
        total_files_changed = 0
        authors = set()

        for commit in commits_raw[:50]:  # Limit to 50 commits for performance
            try:
                commit_sha = commit.get("sha", "")
                commit_details = connection.get_commit_diff_summary(owner, repo, commit_sha)

                # Extract commit data
                commit_author = commit_details.get("author", {}).get("name", "")
                if commit_author:
                    authors.add(commit_author)

                # Calculate stats
                stats = commit_details.get("stats", {})
                additions = stats.get("additions", 0)
                deletions = stats.get("deletions", 0)
                files_changed = len(commit_details.get("files", []))

                total_additions += additions
                total_deletions += deletions
                total_files_changed += files_changed

                detailed_commit = {
                    "sha": commit_sha,
                    "message": commit_details.get("message", ""),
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
                    "files": commit_details.get("files", []),
                    "stats": stats,
                }
                detailed_commits.append(detailed_commit)

            except Exception as e:
                logger.warning(
                    "Error getting detailed info for commit %s: %s", commit.get("sha", "unknown"), e
                )
                # Add basic commit info even if detailed fetch fails
                basic_commit = {
                    "sha": commit.get("sha", ""),
                    "message": commit.get("commit", {}).get("message", ""),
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
        }

        return {
            "repository": {"owner": owner, "name": repo, "full_name": f"{owner}/{repo}"},
            "period_statistics": period_stats,
            "commits": detailed_commits,
            "total_commits_found": len(detailed_commits),
        }

    except Exception as e:
        logger.error("Error getting detailed commits for %s/%s: %s", owner, repo, e)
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
