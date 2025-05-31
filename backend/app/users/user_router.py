from uuid import UUID

from app.auth.authenticate import authenticate
from app.auth.user_profile import UserFromAuthDep
from app.users.user_model import User
from app.users.user_repository import UserRepository
from fastapi import APIRouter, Depends, HTTPException

router = APIRouter(prefix="/users", tags=["users"])


def get_user_repository() -> UserRepository:
    """Dependency to get UserRepository instance."""
    return UserRepository()


@router.get("/{user_id}", dependencies=[Depends(authenticate)])
async def get_user(
    user_id: UUID, user_repo: UserRepository = Depends(get_user_repository)
) -> User:
    """
    Get a user by their ID.

    Args:
        user_id: The UUID of the user to retrieve.
        user_repo: UserRepository dependency.

    Returns:
        User object if found.

    Raises:
        HTTPException: 404 if user not found.
    """
    user = await user_repo.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("", status_code=201)
async def create_user(
    user: UserFromAuthDep, user_repo: UserRepository = Depends(get_user_repository)
) -> User:
    """
    Create a new user.

    Args:
        user: User object to create.
        user_repo: UserRepository dependency.

    Returns:
        Created User object.

    Raises:
        HTTPException: 500 if user creation fails.
    """
    existing_user = await user_repo.get_user_by_email(user.email or "")
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")

    created_user = await user_repo.create_user(user)
    if not created_user:
        raise HTTPException(status_code=500, detail="Failed to create user")
    return created_user
