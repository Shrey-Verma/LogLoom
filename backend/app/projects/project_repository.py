import logging
from typing import TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:
    from supabase import PostgrestAPIResponse

from app.auth.supabase.supabase_client import (
    AsyncSupabaseClient,
    supabase_client,
)
from app.projects.models import Project

logger = logging.getLogger(__name__)


class ProjectRepository:
    """Repository for interacting with the projects table in Supabase."""

    _TABLE_NAME = "projects"
    _USER_PROJECT_TABLE_NAME = "user_projects"

    def __init__(self, client: AsyncSupabaseClient | None = None) -> None:
        """Initialize the ProjectRepository.

        Args:
            client: A configured Supabase client instance. Defaults to global client.

        """
        self.client = client or supabase_client()

    def _convert_response_to_project(self, project_data: dict) -> Project:
        """Convert raw project data from Supabase response to Project model.

        Args:
            project_data: Raw project data from Supabase response.

        Returns:
            A Project object.

        """
        # Convert string UUIDs back to UUID objects for model validation if necessary.
        # Pydantic v2 generally handles string-to-UUID conversion automatically.
        # However, explicit conversion can be kept for clarity or specific cases.
        if "id" in project_data and isinstance(project_data["id"], str):
            project_data["id"] = UUID(project_data["id"])

        # Pydantic's model_validate will handle datetime parsing from ISO strings
        # and JSON string parsing for document_information if it's a text field.
        return Project.model_validate(project_data)

    async def get_project(self, project_id: UUID) -> Project | None:
        """Fetch a project by its ID from the Supabase table.

        Args:
            project_id: The ID of the project to retrieve.

        Returns:
            A Project object if found, otherwise None.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME).select("*").eq("id", str(project_id)).execute()
            )

            if response.data:
                # Assuming 'id' is unique, so response.data should contain at most one item.
                return self._convert_response_to_project(response.data[0])
            return None
        except Exception as e:
            logger.error("Error getting project %s: %s", project_id, e)
            return None

    async def get_projects_by_user(self, user_id: UUID) -> list[Project]:
        """Fetch all projects for a specific user from the Supabase table.

        This method assumes that the 'projects' table has a 'user_id' column.

        Args:
            user_id: The ID of the user whose projects to retrieve.

        Returns:
            A list of Project objects.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .select("*")
                .eq("user_id", str(user_id))  # Assumes 'user_id' column exists
                .execute()
            )

            if response.data:
                return [self._convert_response_to_project(item_data) for item_data in response.data]
            return []
        except Exception as e:
            logger.error("Error getting projects for user %s: %s", user_id, e)
            return []

    async def create_project(self, project: Project, user_id: UUID) -> Project | None:
        """Create a new project in the Supabase table.

        This method assumes that the 'projects' table has 'user_id' and 'updated_at' columns.
        The 'created_at' and 'updated_at' fields in the table will be set by this method.

        Args:
            project: A Project object to be created. Its 'id' and 'created_at' fields
                     will be used, but 'created_at' will be overwritten with current time.
            user_id: The ID of the user creating the project.

        Returns:
            The created Project object if successful, otherwise None.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .insert(project.model_dump(mode="json"))
                .execute()
            )

            user_project_data = {
                "user_id": str(user_id),
                "project_id": str(project.id),
            }
            await (
                self.client.table(self._USER_PROJECT_TABLE_NAME).insert(user_project_data).execute()
            )

            if response.data:
                return self._convert_response_to_project(response.data[0])
            return None
        except Exception as e:
            logger.error("Error creating project for user %s: %s", user_id, e)
            return None

    async def update_project(self, project_id: UUID, update_data: dict) -> Project | None:
        """Update an existing project in the Supabase table.

        Args:
            project_id: The ID of the project to update.
            update_data: A dictionary containing the fields to update.

        Returns:
            The updated Project object if successful, otherwise None.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .update(update_data)
                .eq("id", str(project_id))
                .execute()
            )

            if response.data:
                return self._convert_response_to_project(response.data[0])
            return None
        except Exception as e:
            logger.error("Error updating project %s: %s", project_id, e)
            return None

    async def delete_project(self, project_id: UUID) -> bool:
        """Delete a project from the Supabase table.

        Args:
            project_id: The ID of the project to delete.

        Returns:
            True if deleted successfully, otherwise False.

        """
        try:
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME).delete().eq("id", str(project_id)).execute()
            )
            # response.data contains the deleted records. If empty, nothing was deleted.
            return bool(response.data)
        except Exception as e:
            logger.error("Error deleting project %s: %s", project_id, e)
            return False
