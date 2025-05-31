from uuid import UUID

from app.auth.supabase.supabase_client import (
    AsyncSupabaseClient,
    supabase_client,
)
from app.auth.supabase.supabase_user import SupabaseUser
from app.users.mapper import map_supabase_user_to_user
from app.users.user_model import User
from supabase import PostgrestAPIResponse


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

    async def get_user(self, user_id: UUID) -> User | None:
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
                return User.model_validate(response.data[0])
            return None
        except Exception as e:
            # Consider more robust error handling/logging in a real application
            print(f"Error fetching user by ID {user_id}: {e}")
            return None

    async def get_user_by_email(self, email: str) -> User | None:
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
                return User.model_validate(response.data)
            return None
        except Exception as e:
            # Handle potential errors, e.g., multiple users found if not using .single()
            print(f"Error fetching user by email {email}: {e}")
            return None

    async def create_user(self, user: SupabaseUser) -> User | None:
        """
        Creates a new user in the Supabase table.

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
            return User.model_validate(response.data[0])
        except Exception as e:
            print(f"Error creating user: {e}")
            return None
