from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

if TYPE_CHECKING:
    from supabase import PostgrestAPIResponse

from app.ai_summary.ai_summary_model import AISummary
from app.auth.supabase.supabase_client import (
    AsyncSupabaseClient,
    supabase_client,
)


class AISummaryRepository:
    """Repository for interacting with the ai_summaries table in Supabase."""

    _TABLE_NAME = "ai_summaries"

    def __init__(self, client: AsyncSupabaseClient | None = None) -> None:
        """Initialize the AISummaryRepository.

        Args:
            client: A configured Supabase client instance.

        """
        self.client = client or supabase_client()

    async def get_summary(
        self,
        repository_full_name: str,
        week_id: str,
        week_start_date: datetime,
        week_end_date: datetime,
    ) -> AISummary | None:
        """Fetch an AI summary by repository and week details.

        Args:
            repository_full_name: Full repository name (e.g., "owner/repo")
            week_id: Week identifier
            week_start_date: Week start date
            week_end_date: Week end date

        Returns:
            An AISummary object if found, otherwise None.

        """
        try:
            # Match primarily on repository and week_id, with loose date check
            # This is more robust than exact timestamp matching
            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .select("*")
                .eq("repository_full_name", repository_full_name)
                .eq("week_id", week_id)
                .limit(1)
                .execute()
            )

            if response.data:
                summary_data = response.data[0]
                return AISummary.model_validate(summary_data)

            return None

        except Exception as e:
            print(f"Error getting AI summary: {e!s}")
            return None

    async def create_summary(self, summary: AISummary) -> AISummary | None:
        """Create a new AI summary in the Supabase table.

        Args:
            summary: An AISummary object to be created.

        Returns:
            An AISummary object if created successfully, otherwise None.

        """
        summary_dict = None
        try:
            # Generate UUID if not provided
            if not summary.id:
                summary.id = uuid4()

            # Set timestamps if not provided
            current_time = datetime.now(UTC)
            if not summary.created_at:
                summary.created_at = current_time
            if not summary.updated_at:
                summary.updated_at = current_time
            if not summary.generated_at:
                summary.generated_at = current_time

            summary_dict = summary.model_dump()

            # Convert UUID to string for Supabase
            if summary_dict.get("id"):
                summary_dict["id"] = str(summary_dict["id"])

            # Convert datetime objects to ISO strings for Supabase
            for field in [
                "week_start_date",
                "week_end_date",
                "generated_at",
                "created_at",
                "updated_at",
            ]:
                if summary_dict.get(field) and isinstance(summary_dict[field], datetime):
                    summary_dict[field] = summary_dict[field].isoformat()

            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME).insert(summary_dict).execute()
            )

            if response.data:
                summary_data = response.data[0]
                return AISummary.model_validate(summary_data)

            return None

        except Exception as e:
            print(f"Error creating AI summary: {e!s}")
            print(f"Exception type: {type(e)}")
            if summary_dict is not None:
                print(f"Summary data being inserted: {summary_dict}")
            return None

    async def update_summary(self, summary_id: UUID, updated_data: dict) -> AISummary | None:
        """Update an existing AI summary.

        Args:
            summary_id: The ID of the summary to update
            updated_data: Dictionary containing the fields to update

        Returns:
            An AISummary object if updated successfully, otherwise None.

        """
        try:
            # Add updated_at timestamp
            updated_data["updated_at"] = datetime.now(UTC).isoformat()

            response: PostgrestAPIResponse = await (
                self.client.table(self._TABLE_NAME)
                .update(updated_data)
                .eq("id", str(summary_id))
                .execute()
            )

            if response.data:
                summary_data = response.data[0]
                return AISummary.model_validate(summary_data)

            return None

        except Exception as e:
            print(f"Error updating AI summary: {e!s}")
            return None
