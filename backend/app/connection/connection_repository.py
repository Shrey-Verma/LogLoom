from uuid import UUID

from supabase import PostgrestAPIResponse

from backend.app.auth.supabase.supabase_client import (
    AsyncSupabaseClient,
    supabase_client,
)
from backend.app.connection.connection_model import Connection


class ConnectionRepository:
    """
    Repository for interacting with the connection table in Supabase.
    """

    _TABLE_NAME = "connections"

    def __init__(self, client: AsyncSupabaseClient | None = None):
        """
        Initializes the ConnectionRepository.

        Args:
            supabase_client: A configured Supabase client instance.
        """
        self.client = client or supabase_client()

    async def get_connection(self, connection_id: UUID) -> Connection | None:
        """
        Fetches a connection by its ID from the Supabase table.

        Args:
            connection_id: The ID of the connection to retrieve.

        Returns:
            A Connection object if found, otherwise None.
        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .select("*")
                .eq("id", str(connection_id))
                .execute()
            )

            if response.data:
                # Assuming ID is unique, return the first item
                return Connection.model_validate(response.data[0])
            return None
        except Exception as e:
            # Consider more robust error handling/logging in a real application
            print(f"Error fetching connection by ID {connection_id}: {e}")
            return None

    async def get_connection_by_user_id(self, user_id: UUID) -> Connection | None:
        """
        Fetches a connection by user ID from the Supabase table.

        Args:
            user_id: The user ID associated with the connection to retrieve.

        Returns:
            A Connection object if found, otherwise None.
        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .select("*")
                .eq("user_id", str(user_id))
                .single()
                .execute()
            )
            if response.data:
                return Connection.model_validate(response.data)
            return None
        except Exception as e:
            print(f"Error fetching connection by user ID {user_id}: {e}")
            return None
