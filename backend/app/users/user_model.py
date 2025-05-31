from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr


class User(BaseModel):
    """Pydantic model representing a user in the system."""

    id: UUID
    email: EmailStr
    created_at: datetime
    has_access: bool = False
    is_onboarded: bool = False
    updated_at: datetime
    name: Optional[str] = None
    avatar: Optional[str] = None

    class Config:
        from_attributes = True
