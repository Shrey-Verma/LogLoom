import logging

from fastapi import (
    APIRouter,
    Depends,
)

from app.auth.authenticate import authenticate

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
