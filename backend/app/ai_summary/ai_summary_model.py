from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AISummary(BaseModel):
    """AI Summary model representing the ai_summaries table."""

    id: UUID | None = None
    repository_owner: str
    repository_name: str
    repository_full_name: str
    week_id: str
    week_title: str
    week_start_date: datetime
    week_end_date: datetime
    week_status: str
    ai_summary: str
    ai_model: str | None = None
    project_statistics: dict[str, Any] | None = None
    generated_at: datetime | None = None
    metadata: dict[str, Any] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
