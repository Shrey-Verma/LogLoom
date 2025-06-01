import hashlib
import hmac
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.auth.authenticate import authenticate
from app.connections.github.app_connection import GitHubAppConnectionData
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


@router.get("/repositories")
async def get_github_app_repositories() -> dict[str, Any]:
    """Get repositories for the default GitHub App installation."""
    try:
        # Use the default installation ID from settings
        if not settings.github_app_installation_id:
            raise HTTPException(status_code=401, detail="No GitHub App installation configured")

        connection = GitHubAppConnectionData.from_installation_id(
            settings.github_app_installation_id
        )
        repositories = connection.list_repositories()
        return {
            "repositories": [repo.model_dump() for repo in repositories],
            "installation_id": settings.github_app_installation_id,
            "total_count": len(repositories),
        }
    except Exception as e:
        logger.error("Error getting repositories for default installation: %s", e)
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/installations")
async def list_github_app_installations() -> dict[str, Any]:
    """List all GitHub App installations."""
    try:
        # This requires App-level authentication (JWT)
        connection = GitHubAppConnectionData.get_installation_access_token()
        installations = connection.get_app_installations()
        return {"installations": installations}
    except Exception as e:
        logger.error("Error listing installations: %s", e)
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/installation/{installation_id}/repositories")
async def get_installation_repositories(installation_id: str) -> dict[str, Any]:
    """Get repositories for a specific installation."""
    try:
        connection = GitHubAppConnectionData.from_installation_id(installation_id)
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
        connection = GitHubAppConnectionData.from_installation_id(installation_id)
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
    owner: str, repo: str, installation_id: str | None = None
) -> dict[str, Any]:
    """Get detailed information about a specific repository including pull request statistics."""
    try:
        # Use provided installation_id or fall back to default from settings
        inst_id = installation_id or settings.github_app_installation_id
        if not inst_id:
            raise HTTPException(status_code=401, detail="No GitHub App installation configured")

        connection = GitHubAppConnectionData.from_installation_id(inst_id)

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

        # REMOVE THIS BROKEN CODE:
        # for pr in pull_requests:
        #     pr.comments = connection.get_pull_request_comments(owner, repo, pr.number)
        #     pr.commits = connection.get_pull_request_commits(owner, repo, pr.number)
        #     pr.reviews = connection.get_pull_request_reviews(owner, repo, pr.number)
        #     pr.files = connection.get_pull_request_files(owner, repo, pr.number)
        #     pr.last_commit = connection.get_pull_request_last_commit(owner, repo, pr.number)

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
            # REMOVE THESE UNDEFINED VARIABLES:
            # "comments": comments,
            # "commits": commits, 
            # "reviews": reviews,
            # "files": files,
            # "last_commit": last_commit,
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
        connection = GitHubAppConnectionData.from_installation_id(installation_id)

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


def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify GitHub webhook signature."""
    if not secret:
        return False

    expected_signature = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()

    return hmac.compare_digest(f"sha256={expected_signature}", signature)


@router.post("/webhook")
async def github_app_webhook(request: Request) -> dict[str, Any]:
    """Handle GitHub App webhook events."""
    try:
        payload = await request.body()
        signature = request.headers.get("X-Hub-Signature-256", "")
        event_type = request.headers.get("X-GitHub-Event", "")

        # Verify webhook signature if secret is configured
        if settings.github_webhook_secret:
            if not verify_webhook_signature(payload, signature, settings.github_webhook_secret):
                raise HTTPException(status_code=401, detail="Invalid webhook signature")
        else:
            logger.warning("Webhook signature verification skipped - no secret configured")

        # Parse the JSON payload
        import json

        event_data = json.loads(payload.decode("utf-8"))

        logger.info("Received GitHub webhook event: %s", event_type)

        # Handle different event types
        if event_type == "installation":
            return await handle_installation_event(event_data)
        elif event_type == "installation_repositories":
            return await handle_installation_repositories_event(event_data)
        elif event_type == "push":
            return await handle_push_event(event_data)
        elif event_type == "pull_request":
            return await handle_pull_request_event(event_data)
        else:
            logger.info("Unhandled webhook event type: %s", event_type)
            return {"status": "ignored", "event_type": event_type}

    except Exception as e:
        logger.error("Error handling webhook: %s", e)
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
        connection = GitHubAppConnectionData.from_installation_id(installation_id)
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

        # Construct the frontend redirect URL
        frontend_redirect_url = (
            f"http://localhost:3000/en/github/projects?installation_id={installation_id}"
        )

        if state:
            frontend_redirect_url += f"&state={state}"

        # Return a redirect response to the frontend
        return RedirectResponse(url=frontend_redirect_url, status_code=302)

    except Exception as e:
        logger.error("Error in setup callback: %s", e)
        # Redirect to GitHub setup page on error
        return RedirectResponse(url="http://localhost:3000/en/github", status_code=302)
