import logging
from datetime import UTC, datetime
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
)

from app.ai_summary.ai_summary_model import AISummary
from app.ai_summary.ai_summary_repository import AISummaryRepository
from app.auth.authenticate import authenticate
from model.app import generate_ai_summary, flatten_json
from settings import settings

router = APIRouter(
    prefix="",
    tags=["api"],
    include_in_schema=True,
)
logger = logging.getLogger(__name__)


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now(UTC).isoformat()}


@router.get("/", dependencies=[Depends(authenticate)])
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {"message": "Welcome to the Gebind AI Summary API", "timestamp": datetime.now(UTC).isoformat()}


@router.get("/ai-summary")
async def ai_summary(request: Request) -> dict[str, Any]:
    """Generate AI summary response with JSON output.

    This endpoint demonstrates the AI summary functionality.
    For production use with POST data, use the /ai-summary POST endpoint.
    """
    try:
        sample_data = {
            "repository": {"name": "sample-repo", "owner": "sample-user"},
            "statistics": {"total_prs": 5, "open_prs": 2},
        }
        result = generate_ai_summary(sample_data)
        logger.info("AI summary generated successfully")
        return result

    except Exception as e:
        logger.error("Error generating AI summary: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/ai-summary")
async def ai_summary_post(data: dict[str, Any] | None = None) -> dict[str, Any]:
    """Generate AI summary response with JSON output via POST request.

    This endpoint accepts JSON data in the request body and returns an AI-generated summary.
    """
    try:
        result = generate_ai_summary(data)
        logger.info("AI summary generated successfully via POST")
        return result

    except Exception as e:
        logger.error("Error generating AI summary via POST: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/ai-summary/debug-flatten")
async def debug_flatten_json(data: dict[str, Any]) -> dict[str, Any]:
    """Debug endpoint to test JSON flattening functionality.
    
    This endpoint shows the before/after structure of JSON flattening.
    Send any nested JSON structure to see how it gets flattened.
    """
    try:
        flattened_data = flatten_json(data)
        
        return {
            "status": "success",
            "original_data": data,
            "flattened_data": flattened_data,
            "statistics": {
                "original_keys": len(str(data).split('"')),
                "flattened_keys": len(flattened_data),
                "original_size_chars": len(str(data)),
                "flattened_size_chars": len(str(flattened_data)),
                "sample_flattened_keys": list(flattened_data.keys())[:20]  # First 20 keys
            },
            "timestamp": datetime.now(UTC).isoformat(),
        }
    
    except Exception as e:
        logger.error("Error in debug flatten endpoint: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.get("/ai-summary/check")
async def check_ai_summary(request: Request) -> dict[str, Any]:
    """Check if an AI summary already exists for the given repository and week.

    Query parameters:
    - repository_full_name: Full repository name (e.g., "owner/repo")
    - week_id: Week identifier
    - week_start_date: Week start date (ISO format) - optional
    - week_end_date: Week end date (ISO format) - optional
    """
    try:
        query_params = dict(request.query_params)
        repository_full_name = query_params.get("repository_full_name")
        week_id = query_params.get("week_id")
        week_start_date_str = query_params.get("week_start_date")
        week_end_date_str = query_params.get("week_end_date")

        # Only require repository and week_id
        if not all([repository_full_name, week_id]):
            return {
                "status": "error",
                "error": "Missing required parameters: repository_full_name, week_id",
                "timestamp": datetime.now(UTC).isoformat(),
            }

        # Parse dates if provided (for backwards compatibility)
        week_start_date = None
        week_end_date = None
        if week_start_date_str and week_end_date_str:
            try:
                week_start_date = datetime.fromisoformat(week_start_date_str.replace("Z", "+00:00"))
                week_end_date = datetime.fromisoformat(week_end_date_str.replace("Z", "+00:00"))
            except ValueError as e:
                return {
                    "status": "error",
                    "error": f"Invalid date format: {e}",
                    "timestamp": datetime.now(UTC).isoformat(),
                }

        # Check database for existing summary
        if not repository_full_name or not week_id:
            return {
                "status": "error",
                "error": "Missing repository or week parameters",
                "timestamp": datetime.now(UTC).isoformat(),
            }

        repository = AISummaryRepository()
        existing_summary = await repository.get_summary(
            repository_full_name=repository_full_name,
            week_id=week_id,
            week_start_date=week_start_date or datetime.now(UTC),  # Dummy values since not used
            week_end_date=week_end_date or datetime.now(UTC),
        )

        logger.info("Checking for existing AI summary: %s - %s", repository_full_name, week_id)

        if existing_summary:
            return {
                "status": "found",
                "ai_summary": existing_summary.model_dump(),
                "timestamp": datetime.now(UTC).isoformat(),
            }
        else:
            return {
                "status": "not_found",
                "ai_summary": None,
                "timestamp": datetime.now(UTC).isoformat(),
            }

    except Exception as e:
        logger.error("Error checking existing AI summary: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/ai-summary/save")
async def save_ai_summary(data: dict[str, Any]) -> dict[str, Any]:
    """Save an AI summary to the database.

    Expected data structure:
    {
        "repository_owner": str,
        "repository_name": str,
        "repository_full_name": str,
        "week_id": str,
        "week_title": str,
        "week_start_date": str (ISO format),
        "week_end_date": str (ISO format),
        "week_status": str,
        "ai_summary": str,
        "ai_model": str,
        "project_statistics": dict,
        "generated_at": str (ISO format),
        "metadata": dict
    }
    """
    try:
        # Validate required fields
        required_fields = [
            "repository_owner",
            "repository_name",
            "repository_full_name",
            "week_id",
            "week_title",
            "week_start_date",
            "week_end_date",
            "week_status",
            "ai_summary",
        ]

        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            return {
                "status": "error",
                "error": f"Missing required fields: {', '.join(missing_fields)}",
                "timestamp": datetime.now(UTC).isoformat(),
            }

        # Parse dates
        try:
            week_start_date = datetime.fromisoformat(data["week_start_date"].replace("Z", "+00:00"))
            week_end_date = datetime.fromisoformat(data["week_end_date"].replace("Z", "+00:00"))
            generated_at = None
            if data.get("generated_at"):
                generated_at = datetime.fromisoformat(data["generated_at"].replace("Z", "+00:00"))
        except ValueError as e:
            return {
                "status": "error",
                "error": f"Invalid date format: {e}",
                "timestamp": datetime.now(UTC).isoformat(),
            }

        # Create AISummary object
        ai_summary = AISummary(
            repository_owner=data["repository_owner"],
            repository_name=data["repository_name"],
            repository_full_name=data["repository_full_name"],
            week_id=data["week_id"],
            week_title=data["week_title"],
            week_start_date=week_start_date,
            week_end_date=week_end_date,
            week_status=data["week_status"],
            ai_summary=data["ai_summary"],
            ai_model=data.get("ai_model"),
            project_statistics=data.get("project_statistics"),
            generated_at=generated_at,
            metadata=data.get("metadata"),
        )

        # Save to database
        repository = AISummaryRepository()
        saved_summary = await repository.create_summary(ai_summary)

        if saved_summary:
            logger.info(
                "Successfully saved AI summary to database: %s - %s",
                data["repository_full_name"],
                data["week_id"],
            )
            return {
                "status": "success",
                "message": "AI summary saved successfully",
                "id": str(saved_summary.id),
                "repository_full_name": data["repository_full_name"],
                "week_id": data["week_id"],
                "timestamp": datetime.now(UTC).isoformat(),
            }
        else:
            return {
                "status": "error",
                "error": "Failed to save AI summary to database",
                "timestamp": datetime.now(UTC).isoformat(),
            }

    except Exception as e:
        logger.error("Error saving AI summary: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }
