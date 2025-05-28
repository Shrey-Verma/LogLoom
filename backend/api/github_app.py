import logging
from typing import Dict, Any

from fastapi import APIRouter, HTTPException, Request, Depends
from fastapi.responses import RedirectResponse
from app.connections.github.app_connection import GitHubAppConnectionData
from settings import settings
import hmac
import hashlib

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/github/app", tags=["github-app"])


@router.get("/install-url")
async def get_github_app_install_url():
    """Get the GitHub App installation URL."""
    if not settings.github_app_id:
        raise HTTPException(status_code=500, detail="GitHub App ID not configured")
    
    # GitHub App installation URL
    install_url = f"https://github.com/settings/installations/{settings.github_app_installation_id}"
    
    return {"installUrl": install_url}


@router.get("/installations")
async def list_github_app_installations():
    """List all GitHub App installations."""
    try:
        # This requires App-level authentication (JWT)
        connection = GitHubAppConnectionData.get_installation_access_token()
        installations = connection.get_app_installations()
        return {"installations": installations}
    except Exception as e:
        logger.error(f"Error listing installations: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/installation/{installation_id}/repositories")
async def get_installation_repositories(installation_id: str):
    """Get repositories for a specific installation."""
    try:
        connection = GitHubAppConnectionData.from_installation_id(installation_id)
        repositories = connection.list_repositories()
        return {
            "repositories": [repo.model_dump() for repo in repositories],
            "installation_id": installation_id
        }
    except Exception as e:
        logger.error(f"Error getting repositories for installation {installation_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/installation/{installation_id}/health")
async def check_installation_health(installation_id: str):
    """Check the health of a GitHub App installation."""
    try:
        connection = GitHubAppConnectionData.from_installation_id(installation_id)
        health = connection.check_connection_health()
        return {
            "installation_id": installation_id,
            "healthy": health.healthy,
            "error": health.error
        }
    except Exception as e:
        logger.error(f"Error checking health for installation {installation_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify GitHub webhook signature."""
    if not secret:
        return False
    
    expected_signature = hmac.new(
        secret.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(f"sha256={expected_signature}", signature)


@router.post("/webhook")
async def github_app_webhook(request: Request):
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
        event_data = json.loads(payload.decode('utf-8'))
        
        logger.info(f"Received GitHub webhook event: {event_type}")
        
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
            logger.info(f"Unhandled webhook event type: {event_type}")
            return {"status": "ignored", "event_type": event_type}
            
    except Exception as e:
        logger.error(f"Error handling webhook: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


async def handle_installation_event(event_data: Dict[str, Any]):
    """Handle GitHub App installation events."""
    action = event_data.get("action")
    installation = event_data.get("installation", {})
    installation_id = installation.get("id")
    
    logger.info(f"Installation {action}: {installation_id}")
    
    if action == "created":
        # App was installed
        logger.info(f"GitHub App installed with ID: {installation_id}")
        # You can store this installation_id in your database here
        
    elif action == "deleted":
        # App was uninstalled
        logger.info(f"GitHub App uninstalled with ID: {installation_id}")
        # You can remove this installation_id from your database here
        
    return {"status": "processed", "action": action, "installation_id": installation_id}


async def handle_installation_repositories_event(event_data: Dict[str, Any]):
    """Handle repository addition/removal events."""
    action = event_data.get("action")
    installation_id = event_data.get("installation", {}).get("id")
    
    logger.info(f"Installation repositories {action}: {installation_id}")
    
    return {"status": "processed", "action": action, "installation_id": installation_id}


async def handle_push_event(event_data: Dict[str, Any]):
    """Handle push events."""
    repository = event_data.get("repository", {})
    repo_name = repository.get("full_name")
    
    logger.info(f"Push event for repository: {repo_name}")
    
    return {"status": "processed", "event_type": "push", "repository": repo_name}


async def handle_pull_request_event(event_data: Dict[str, Any]):
    """Handle pull request events."""
    action = event_data.get("action")
    pull_request = event_data.get("pull_request", {})
    pr_number = pull_request.get("number")
    repository = event_data.get("repository", {})
    repo_name = repository.get("full_name")
    
    logger.info(f"Pull request {action} for PR #{pr_number} in {repo_name}")
    
    return {
        "status": "processed", 
        "event_type": "pull_request", 
        "action": action,
        "pr_number": pr_number,
        "repository": repo_name
    } 