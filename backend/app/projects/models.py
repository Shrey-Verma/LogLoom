import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Project(BaseModel):
    """Represents a project."""

    id: uuid.UUID
    created_at: datetime
    name: str
    websites_information: str | None = None
    document_information: dict[str, str] | None = None
    prompt_instructions_style: str | None = None

    model_config = ConfigDict(from_attributes=True)
