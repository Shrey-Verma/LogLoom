import datetime
from datetime import UTC
from uuid import UUID

from app.emails.email_model import Email
from app.data.redis import RedisCache

DEFAULT_LIMIT = 25


class EmailRedisCache(RedisCache[Email]):
    """Redis implementation of EmailDatasource."""

    def get_email_key(self, user_id: UUID, email_id: str) -> str:
        """Get Redis key for an email.

        Args:
        ----
            email_id (str): Email ID

        Returns:
        -------
            str: Redis key

        """
        return f"email:{user_id}:{str(email_id)}"

    def _get_zadd_key(self, user_id: UUID) -> str:
        return f"zaddemail:{user_id}"

    async def set_email_key(self, user_id: UUID, email: Email) -> None:
        """Set Redis key for an email.

        Args:
        ----
            email_id (str): Email ID
            email (GmailMessage): Email

        Returns:
        -------
            None

        """
        email_key = self.get_email_key(user_id, email.external_id)
        await self.set(email_key, email)
        await self.zadd(
            self._get_zadd_key(user_id),
            email.created_at.astimezone(UTC).timestamp(),
            email.external_id,
        )

    async def get_all_sorted(
        self, user_id: UUID, limit: int = DEFAULT_LIMIT
    ) -> list[Email]:
        """Get all emails sorted by timestamp from most recent.

        Returns:
        -------
            list[Email]: List of emails sorted by timestamp
        """
        # Get all email IDs sorted by score (timestamp) in descending order
        email_ids = await self.redis.zrevrange(
            self._get_zadd_key(user_id), 0, limit - 1
        )
        if not email_ids:
            return []

        # Get all emails for the IDs
        emails = []
        for email_id in email_ids:
            email = await self.get(
                self.get_email_key(user_id, email_id.decode("utf-8"))
            )
            if email:
                emails.append(email)
        return emails

    async def get_all_sorted_until_date(
        self, user_id: UUID, date: datetime.datetime
    ) -> list[Email]:
        """Get all emails sorted by timestamp from most recent until a given date.

        Returns:
        -------
            list[Email]: List of emails sorted by timestamp
        """
        # Get all email IDs sorted by score (timestamp) in descending order
        email_ids = await self.redis.zrevrangebyscore(
            self._get_zadd_key(user_id), date.timestamp(), 0
        )
        return await self.get_all_sorted(user_id, limit=len(email_ids))

    async def get_most_recent_email(
        self, user_id: UUID, limit: int = DEFAULT_LIMIT
    ) -> Email | None:
        """Get the most recent email.

        Returns:
        -------
            Email | None: Most recent email or None if no emails exist
        """
        # Get the email ID with highest score (most recent timestamp)
        email_id = await self.redis.zrevrange(self._get_zadd_key(user_id), 0, limit - 1)
        if not email_id:
            return None

        return await self.get(self.get_email_key(user_id, email_id[0].decode("utf-8")))

    async def has_email(self, user_id: UUID, email_id: str) -> bool:
        """Check if an email exists in the cache.

        Args:
        ----
            user_id (str): User ID
            email_id (str): Email ID

        Returns:
        -------
            bool: Whether the email exists in cache
        """
        return await self.contains_key(self.get_email_key(user_id, email_id))
