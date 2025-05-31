from typing import Annotated
from uuid import UUID

from app.auth.bearer_token import AuthResponseDep
from app.auth.supabase.supabase_user import SupabaseUser
from app.dependencies import UserRepositoryDep
from app.users.user_model import User
from fastapi import Depends, HTTPException
from starlette import status


async def get_user(auth: AuthResponseDep) -> SupabaseUser:
    """Get current user from auth response.

    This is the user from auth.users supabase table
    """
    current_user: SupabaseUser | None = auth.user
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No authenticated user found",
        )
    return current_user


async def get_user_from_auth(
    auth: AuthResponseDep, user_repository: UserRepositoryDep
) -> User:
    """Get authenticated user from auth response.

    Retrieves the currently authenticated user from the auth.users Supabase table
    and verifies their existence.

    Args:
        auth: Authentication response containing user info
        user_repository: Repository for user operations

    Returns:
        User: The authenticated user object

    Raises:
        HTTPException: If user is not authenticated or not found in database
    """
    user_not_found_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No authenticated user found",
    )

    if not auth.user:
        raise user_not_found_error

    user = await user_repository.get_user(UUID(auth.user.id))
    if not user:
        raise user_not_found_error

    return user


# This user is from our own user table
UserAuthProfileDep = Annotated[User, Depends(get_user_from_auth)]

# This user is from auth.users supabase table
UserFromAuthDep = Annotated[SupabaseUser, Depends(get_user)]
