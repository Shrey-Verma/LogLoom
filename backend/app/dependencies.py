from typing import Annotated
from functools import lru_cache

from fastapi import Depends
from app.users.user_repository import UserRepository


@lru_cache()
def init_user_repository() -> UserRepository:
    return UserRepository()


UserRepositoryDep = Annotated[UserRepository, Depends(init_user_repository)]