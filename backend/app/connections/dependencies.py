from functools import lru_cache

from app.connections.connection_repository import ConnectionRepository


@lru_cache
def get_connection_repository() -> ConnectionRepository:
    """Dependency to get ConnectionRepository instance."""
    return ConnectionRepository()
