from functools import lru_cache

from app.users.user_repository import UserRepository


@lru_cache
def get_user_repository() -> UserRepository:
    """Dependency to get UserRepository instance."""
    return UserRepository()
