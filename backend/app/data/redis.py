import logging
from typing import Generic, TypeVar, get_args

from app.data.run_safe import run_safe
from pydantic import BaseModel
from redis.asyncio.client import Redis as AsyncRedis

T = TypeVar("T", bound=BaseModel)

logger = logging.getLogger(__name__)


class RedisCache(Generic[T]):
    """Cache implementation that serializes/deserializes values as JSON."""

    def __init__(
        self, redis_client: AsyncRedis, ttl_in_seconds: int | None = None
    ) -> None:
        """Initialize cache with Redis client.

        Args:
        ----
            redis_client: Redis client instance
            ttl_in_seconds: Optional async default time-to-live in seconds for all cache entries

        """
        self.redis = redis_client
        self.ttl_in_seconds = ttl_in_seconds
        # Get the actual model type from the generic type parameter
        self.model_type: type[T] = get_args(self.__class__.__orig_bases__[0])[0]  # type: ignore

    async def contains_key(self, key: str) -> bool:
        """Check if key exists in cache.

        Args:
        ----
            key: The key to check

        Returns:
        -------
            True if key exists, False otherwise

        """

        async def _exists_wrapper() -> bool:
            """Get the response of the exists command and convert it to a boolean that indicates success."""
            return bool(await self.redis.exists(key))

        return await run_safe(_exists_wrapper, lambda _: False)

    async def delete(self, key: str) -> bool:
        """Delete key from cache.

        Args:
        ----
            key: The key to delete

        Returns:
        -------
            True if key was deleted, False if key didn't exist

        """

        async def _delete_wrapper() -> bool:
            """Get the response of the delete command and convert it to a boolean that indicates success."""
            return bool(await self.redis.delete(key))

        logger.debug("[Redis Cache] Deleting key %s from cache", key)
        return await run_safe(_delete_wrapper, lambda _: False)

    async def set(self, key: str, value: T, ttl_in_seconds: int | None = None) -> bool:
        """Set single value in cache, serialized as JSON.

        Args:
        ----
            key: The key to set
            value: The value to store
            ttl_in_seconds: Optional time-to-live in seconds, overrides async default if set

        Returns:
        -------
            True if set was successful

        """
        logger.debug(
            "[Redis Cache] Setting key %s in cache with TTL %s",
            key,
            ttl_in_seconds or self.ttl_in_seconds,
        )

        async def _set_wrapper() -> bool:
            """Get the response of the set command and convert it to a boolean that indicates success."""
            return bool(
                await self.redis.set(
                    key,
                    value.model_dump_json(by_alias=True),
                    ex=ttl_in_seconds or self.ttl_in_seconds,
                )
            )

        return await run_safe(
            _set_wrapper,
            lambda _: False,
        )

    async def zadd(self, key: str, timestamp: float, id: str) -> bool:
        """Add an ID to a time-sorted set with the timestamp as score.

        Args:
        ----
            key: The key of the sorted set
            timestamp: Unix timestamp to use as score
            id: The ID to store in the sorted set

        Returns:
        -------
            True if ID was added, False otherwise

        """
        logger.debug(
            "[Redis Cache] Adding ID %s to sorted set %s with timestamp %f",
            id,
            key,
            timestamp,
        )

        async def _zadd_wrapper() -> bool:
            """Get the response of the zadd command and convert it to a boolean that indicates success."""
            return bool(await self.redis.zadd(key, {id: timestamp}))

        return await run_safe(
            _zadd_wrapper,
            lambda _: False,
        )

    async def set_all(
        self, key: str, values: list[T], ttl_in_seconds: int | None = None
    ) -> bool:
        """Set list of values in cache, serialized as JSON.

        Args:
        ----
            key: The key to set
            values: The list of values to store
            ttl_in_seconds: Optional time-to-live in seconds, overrides async default if set

        Returns:
        -------
            True if set was successful

        """
        logger.debug(
            "[Redis Cache] Setting list for key %s in cache with TTL %s",
            key,
            ttl_in_seconds or self.ttl_in_seconds,
        )

        async def _set_all_wrapper() -> bool:
            return await self._set_all_impl(key, values, ttl_in_seconds)

        return await run_safe(_set_all_wrapper, lambda _: False)

    async def _set_all_impl(
        self, key: str, values: list[T], ttl_in_seconds: int | None
    ) -> bool:
        json_values = [value.model_dump_json(by_alias=True) for value in values]
        pipe = self.redis.pipeline()
        pipe.delete(key)
        pipe.rpush(key, *json_values)
        ttl = ttl_in_seconds or self.ttl_in_seconds
        if ttl:
            await pipe.expire(key, ttl)
        results = await pipe.execute()
        return results[0] > 0

    async def get(self, key: str) -> T | None:
        """Get single value for key from cache, deserialized from JSON.

        Args:
        ----
            key: The key to get

        Returns:
        -------
            The deserialized value if found, None otherwise

        """
        logger.debug("[Redis Cache] Getting key %s from cache", key)

        async def _get_wrapper() -> T | None:
            return await self._get_impl(key)

        return await run_safe(_get_wrapper, lambda _: None)

    async def _get_impl(self, key: str) -> T | None:
        value = await self.redis.get(key)
        if value is not None:
            return self.model_type.model_validate_json(value)  # type: ignore
        return None

    async def get_all(self, key: str) -> list[T] | None:
        """Get list of values for key from cache, deserialized from JSON.

        Args:
        ----
            key: The key to get

        Returns:
        -------
            List of deserialized values if found, None otherwise

        """
        logger.debug("[Redis Cache] Getting list for key %s from cache", key)

        async def _get_all_wrapper() -> list[T] | None:
            return await self._get_all_impl(key)

        return await run_safe(_get_all_wrapper, lambda _: None)

    async def _get_all_impl(self, key: str) -> list[T] | None:
        values = await self.redis.lrange(key, 0, -1)  # type: ignore
        if values:
            return [self.model_type.model_validate_json(v) for v in values]  # type: ignore
        return None
