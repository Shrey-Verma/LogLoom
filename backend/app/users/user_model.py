from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr


class User(BaseModel):
    """Pydantic model representing a user in the system."""

    id: UUID
    email: EmailStr
    created_at: datetime
    has_access: bool = False
    is_onboarded: bool = False
    updated_at: datetime
    name: str | None = None
    avatar: str | None = None

    model_config = ConfigDict(from_attributes=True)
