from typing import TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:
    from supabase import PostgrestAPIResponse

from app.auth.supabase.supabase_client import (
    AsyncSupabaseClient,
    supabase_client,
)
from app.auth.supabase.supabase_user import SupabaseUser
from app.users.mapper import map_supabase_user_to_user
from app.users.user_model import User


class UserRepository:
    """Repository for interacting with the user table in Supabase."""

    _TABLE_NAME = "users"

    def __init__(self, client: AsyncSupabaseClient | None = None) -> None:
        """Initialize the UserRepository.

        Args:
            client: A configured Supabase client instance.

        """
        self.client = client or supabase_client()

    async def get_user(self, user_id: UUID) -> User | None:
        """Fetch a user by their ID from the Supabase table.

        Args:
            user_id: The ID of the user to retrieve.

        Returns:
            A User object if found, otherwise None.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME).select("*").eq("id", str(user_id)).execute()
            )

            if response.data:
                user_data = response.data[0]
                # Map supabase user data to User model
                return User.model_validate(user_data)

            return None

        except Exception as e:
            print(f"Error getting user: {e!s}")
            return None

    async def get_user_by_email(self, email: str) -> User | None:
        """Fetch a user by their email from the Supabase table.

        Args:
            email: The email of the user to retrieve.

        Returns:
            A User object if found, otherwise None.

        """
        try:
            # Using single() assumes email is a unique constraint in your table
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME).select("*").eq("email", email).execute()
            )

            if response.data:
                user_data = response.data[0]
                # Map supabase user data to User model
                return User.model_validate(user_data)

            return None

        except Exception as e:
            print(f"Error getting user by email: {e!s}")
            return None

    async def create_user(self, user: SupabaseUser) -> User | None:
        """Create a new user in the Supabase table.

        Args:
            user: A User object to be created.

        Returns:
            A User object if created successfully, otherwise None.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .insert(map_supabase_user_to_user(user).model_dump(mode="json"))
                .execute()
            )

            if response.data:
                user_data = response.data[0]
                return User.model_validate(user_data)

            return None

        except Exception as e:
            print(f"Error creating user: {e!s}")
            return None

    async def user_onboarded(self, user_id: UUID) -> User | None:
        """Set the user's onboarded status to True.

        Args:
            user_id: The ID of the user to update.

        Returns:
            The updated User object if successful, otherwise None.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .update({"is_onboarded": True})
                .eq("id", str(user_id))
                .execute()
            )

            if response.data:
                user_data = response.data[0]
                return User.model_validate(user_data)

        except Exception as e:
            print(f"Error updating user: {e!s}")
            return None
