import logging
from datetime import UTC, datetime
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    Request,
)

from app.auth.authenticate import authenticate
from model.app import generate_ai_summary

router = APIRouter(
    prefix="",
    tags=["api"],
    include_in_schema=True,
)
logger = logging.getLogger(__name__)


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@router.get("/", dependencies=[Depends(authenticate)])
async def root() -> dict[str, str]:
    return {"message": "Hello, World!"}


@router.get("/ai-summary")
async def ai_summary(request: Request) -> dict[str, Any]:
    """Generate AI summary response with JSON output.

    This endpoint accepts optional data and returns an AI-generated summary in JSON format.
    Can be called with query parameters or without for a sample response.
    """
    try:
        # Get query parameters if any
        query_params = dict(request.query_params)

        result = generate_ai_summary(query_params)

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
