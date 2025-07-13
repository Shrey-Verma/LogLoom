import json
import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:
    from supabase import PostgrestAPIResponse

from app.auth.supabase.supabase_client import (
    AsyncSupabaseClient,
    supabase_client,
)
from app.connections.models import UserConnection

logger = logging.getLogger(__name__)


class ConnectionRepository:
    """Repository for interacting with the user_connections table in Supabase."""

    _TABLE_NAME = "connections"

    def __init__(self, client: AsyncSupabaseClient | None = None) -> None:
        """Initialize the ConnectionRepository.

        Args:
            client: A configured Supabase client instance.

        """
        self.client = client or supabase_client()

    def _convert_response_to_user_connection(self, connection_data: dict) -> UserConnection:
        """Convert raw connection data from Supabase response to UserConnection model.

        Args:
            connection_data: Raw connection data from Supabase response.

        Returns:
            A UserConnection object.

        """
        # Convert string UUIDs back to UUID objects for model validation
        if connection_data.get("id"):
            connection_data["id"] = UUID(connection_data["id"])
        if connection_data.get("user_id"):
            connection_data["user_id"] = UUID(connection_data["user_id"])

        # Handle provider_data from encrypted field
        if connection_data.get("encrypted_connection_provider_data"):
            connection_data["provider_data"] = json.loads(
                connection_data["encrypted_connection_provider_data"]
            )

        return UserConnection.model_validate(connection_data)

    async def get_connection(self, connection_id: UUID) -> UserConnection | None:
        """Fetch a connection by its ID from the Supabase table.

        Args:
            connection_id: The ID of the connection to retrieve.

        Returns:
            A UserConnection object if found, otherwise None.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .select("*")
                .eq("id", str(connection_id))
                .execute()
            )

            if response.data:
                connection_data = response.data[0]
                return self._convert_response_to_user_connection(connection_data)

            return None

        except Exception as e:
            logger.error("Error getting connection: %s", str(e))
            return None

    async def get_connections_by_user(self, user_id: UUID) -> list[UserConnection]:
        """Fetch all connections for a specific user from the Supabase table.

        Args:
            user_id: The ID of the user whose connections to retrieve.

        Returns:
            A list of UserConnection objects.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .select("*")
                .eq("user_id", str(user_id))
                .execute()
            )

            if response.data:
                return [
                    self._convert_response_to_user_connection(connection_data)
                    for connection_data in response.data
                ]

            return []

        except Exception as e:
            logger.error("Error getting connections by user: %s", str(e))
            return []

    async def create_connection(self, connection: UserConnection) -> UserConnection | None:
        """Create a new connection in the Supabase table.

        Args:
            connection: A UserConnection object to be created.

        Returns:
            A UserConnection object if created successfully, otherwise None.

        """
        try:
            connections = await self.get_connections_by_user(connection.user_id)
            # Check for duplicate GitHub connections with the same installation_id
            if connection.connection_provider == "github" and connection.provider_data.get(
                "installation_id"
            ):
                installation_id = connection.provider_data["installation_id"]
                for existing_connection in connections:
                    if (
                        existing_connection.connection_provider == "github"
                        and existing_connection.provider_data.get("installation_id")
                        == installation_id
                    ):
                        logger.info(
                            "GitHub connection with installation_id %s already exists, returning existing connection",
                            installation_id,
                        )
                        return existing_connection

            connection_data = connection.model_dump(mode="json")
            connection_data["encrypted_connection_provider_data"] = connection.provider_data
            connection_data["created_at"] = datetime.now(UTC).isoformat()
            connection_data["updated_at"] = datetime.now(UTC).isoformat()
            connection_data.pop("provider_data")

            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME).insert(connection_data).execute()
            )

            if response.data:
                connection_data = response.data[0]
                return self._convert_response_to_user_connection(connection_data)

            return None

        except Exception as e:
            logger.error("Error creating connection: %s", str(e))
            return None

    async def update_connection(
        self, connection_id: UUID, update_data: dict
    ) -> UserConnection | None:
        """Update an existing connection in the Supabase table.

        Args:
            connection_id: The ID of the connection to update
            update_data: Dictionary containing the fields to update

        Returns:
            The updated UserConnection object if successful, otherwise None.

        """
        try:
            if "provider_data" in update_data:
                update_data["encrypted_connection_provider_data"] = update_data["provider_data"]
                update_data.pop("provider_data")

            update_data["updated_at"] = datetime.now(UTC).isoformat()

            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .update(update_data)
                .eq("id", str(connection_id))
                .execute()
            )

            if response.data:
                connection_data = response.data[0]
                return self._convert_response_to_user_connection(connection_data)

            return None

        except Exception as e:
            logger.error("Error updating connection %s: %s", connection_id, e)
            return None

    async def delete_connection(self, connection_id: UUID) -> bool:
        """Delete a connection from the Supabase table.

        Args:
            connection_id: The ID of the connection to delete.

        Returns:
            True if deleted successfully, otherwise False.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME).delete().eq("id", str(connection_id)).execute()
            )

            return response.data is not None

        except Exception as e:
            logger.error("Error deleting connection: %s", str(e))
            return False
