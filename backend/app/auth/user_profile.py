from typing import Annotated
from uuid import UUID

from app.dependencies import UserRepositoryDep
from app.auth.bearer_token import AuthResponseDep
from app.users.user_model import User
from fastapi import Depends, HTTPException
from starlette import status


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


UserAuthProfileDep = Annotated[User, Depends(get_user_from_auth)]
