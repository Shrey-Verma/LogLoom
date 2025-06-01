import logging
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    Request,
)
from typing import Dict, Any, Optional

from app.auth.authenticate import authenticate
from model.app import generate_ai_summary, get_sample_summary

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
async def ai_summary(request: Request) -> Dict[str, Any]:
    """Generate AI summary response with JSON output.
    
    This endpoint accepts optional data and returns an AI-generated summary in JSON format.
    Can be called with query parameters or without for a sample response.
    """
    try:
        # Get query parameters if any
        query_params = dict(request.query_params)
        
        # If no parameters provided, return sample summary
        if not query_params:
            result = get_sample_summary()
        else:
            # Use query parameters as input data
            result = generate_ai_summary(query_params)
        
        logger.info("AI summary generated successfully")
        return result
        
    except Exception as e:
        logger.error(f"Error generating AI summary: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


@router.post("/ai-summary")
async def ai_summary_post(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Generate AI summary response with JSON output via POST request.
    
    This endpoint accepts JSON data in the request body and returns an AI-generated summary.
    """
    try:
        result = generate_ai_summary(data)
        logger.info("AI summary generated successfully via POST")
        return result
        
    except Exception as e:
        logger.error(f"Error generating AI summary via POST: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
