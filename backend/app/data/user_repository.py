from uuid import UUID

from supabase import PostgrestAPIResponse

from backend.app.auth.supabase.supabase_client import (
    AsyncSupabaseClient,
    supabase_client,
)
from backend.app.users.user_model import OurUser


class UserRepository:
    """
    Repository for interacting with the user table in Supabase.
    """

    _TABLE_NAME = "users"

    def __init__(self, client: AsyncSupabaseClient | None = None):
        """
        Initializes the UserRepository.

        Args:
            supabase_client: A configured Supabase client instance.
        """
        self.client = client or supabase_client()

    async def get_user_by_id(self, user_id: UUID) -> OurUser | None:
        """
        Fetches a user by their ID from the Supabase table.

        Args:
            user_id: The ID of the user to retrieve.

        Returns:
            A User object if found, otherwise None.
        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .select("*")
                .eq("id", str(user_id))
                .execute()
            )

            if response.data:
                # Assuming ID is unique, return the first item
                return OurUser.model_validate(response.data[0])
            return None
        except Exception as e:
            # Consider more robust error handling/logging in a real application
            print(f"Error fetching user by ID {user_id}: {e}")
            return None

    async def get_user_by_email(self, email: str) -> OurUser | None:
        """
        Fetches a user by their email from the Supabase table.

        Args:
            email: The email of the user to retrieve.

        Returns:
            A User object if found, otherwise None.
        """
        try:
            # Using single() assumes email is a unique constraint in your table
            # If not unique, remove .single() and handle multiple results
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .select("*")
                .eq("email", email)
                .single()
                .execute()
            )
            if response.data:
                return OurUser.model_validate(response.data)
            return None
        except Exception as e:
            # Handle potential errors, e.g., multiple users found if not using .single()
            print(f"Error fetching user by email {email}: {e}")
            return None
