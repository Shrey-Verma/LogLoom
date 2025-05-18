from datetime import datetime
from uuid import UUID

from app.data.redis import AsyncRedis
from app.emails.email_model import Email
from settings import settings
from supabase import PostgrestAPIResponse

from backend.app.auth.supabase.supabase_client import (
    AsyncSupabaseClient,
    supabase_client,
)
from backend.app.emails.email_cache import EmailRedisCache


class EmailRepository:
    """
    Repository for interacting with emails in both Supabase and Redis cache.
    """

    _TABLE_NAME = "emails"

    def __init__(
        self,
        client: AsyncSupabaseClient | None = None,
        redis_client: AsyncRedis | None = None,
    ):
        """
        Initializes the EmailRepository.

        Args:
            client: A configured Supabase client instance.
            redis_client: A configured Redis client instance.
        """
        self.client = client or supabase_client()
        redis_client = redis_client or AsyncRedis.from_url(settings.redis_url)
        self.cache = EmailRedisCache(redis_client)

    async def create_email(self, email: Email) -> Email | None:
        """
        Create a new email record in Supabase and cache.

        Args:
            email: Email object to create

        Returns:
            Email: Created email object if successful, None otherwise
        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME).insert(email.model_dump()).execute()
            )
            if response.data:
                created_email = Email.model_validate(response.data[0])
                # Cache the email
                await self.cache.set_email_key(created_email.user_id, created_email)
                return created_email
            return None
        except Exception as e:
            print(f"Error creating email: {e}")
            return None

    async def get_email(self, user_id: UUID, email_id: UUID) -> Email | None:
        """
        Retrieve an email by ID from cache first, then Supabase.

        Args:
            user_id: UUID of the user
            email_id: UUID of the email to retrieve

        Returns:
            Email | None: Retrieved email object or None if not found
        """
        try:
            # Try cache first
            cached_email = await self.cache.get(
                self.cache.get_email_key(user_id, str(email_id))
            )
            if cached_email:
                return cached_email

            # Fallback to database
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .select("*")
                .eq("id", str(email_id))
                .single()
                .execute()
            )
            if response.data:
                return Email.model_validate(response.data)
            return None
        except Exception as e:
            print(f"Error fetching email by ID {email_id}: {e}")
            return None

    async def get_user_emails(
        self, user_id: UUID, after_date: datetime | None = None
    ) -> list[Email]:
        """
        Retrieve all emails for a user from cache first, then Supabase.

        Args:
            user_id: UUID of the user
            after_date: Optional datetime to filter emails after

        Returns:
            list[Email]: List of email objects
        """
        try:
            # Try cache first
            if after_date:
                cached_emails = await self.cache.get_all_sorted_until_date(
                    user_id, after_date
                )
            else:
                cached_emails = await self.cache.get_all_sorted(user_id)

            if cached_emails:
                return cached_emails

            # Fallback to database
            query = (
                self.client.table(self._TABLE_NAME).select("*").eq("user_id", user_id)
            )
            if after_date:
                query = query.gte("created_at", after_date.isoformat())

            response: PostgrestAPIResponse = await query.execute()
            if response.data:
                return [Email.model_validate(email) for email in response.data]
            return []
        except Exception as e:
            print(f"Error fetching emails for user {user_id}: {e}")
            return []

    async def delete_email(self, user_id: UUID, email_id: UUID) -> bool:
        """
        Delete an email record from Supabase and cache.

        Args:
            email_id: UUID of the email to delete

        Returns:
            bool: True if deleted successfully, False otherwise
        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .delete()
                .eq("id", str(email_id))
                .execute()
            )
            if bool(response.data):
                # Remove from cache if exists
                email = await self.get_email(user_id, email_id)
                if email:
                    await self.cache.delete(
                        self.cache.get_email_key(email.user_id, str(email_id))
                    )
                return True
            return False
        except Exception as e:
            print(f"Error deleting email {email_id}: {e}")
            return False

    async def mark_as_read(self, user_id: UUID, email_id: UUID) -> bool:
        """
        Mark an email as read in Supabase and cache.

        Args:
            email_id: UUID of the email

        Returns:
            bool: True if marked as read successfully, False otherwise
        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .update({"is_read": True})
                .eq("id", str(email_id))
                .execute()
            )
            if bool(response.data):
                # Update cache if exists
                email = await self.get_email(user_id, email_id)
                if email:
                    email.is_read = True
                    await self.cache.set_email_key(email.user_id, email)
                return True
            return False
        except Exception as e:
            print(f"Error marking email {email_id} as read: {e}")
            return False

    async def mark_as_archived(self, user_id: UUID, email_id: UUID) -> bool:
        """
        Mark an email as archived in Supabase and cache.

        Args:
            email_id: UUID of the email

        Returns:
            bool: True if archived successfully, False otherwise
        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .update({"is_archived": True})
                .eq("id", str(email_id))
                .execute()
            )
            if bool(response.data):
                # Update cache if exists
                email = await self.get_email(user_id, email_id)
                if email:
                    email.is_archived = True
                    await self.cache.set_email_key(email.user_id, email)
                return True
            return False
        except Exception as e:
            print(f"Error marking email {email_id} as archived: {e}")
            return False
