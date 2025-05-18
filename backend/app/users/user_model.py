from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr


class User(BaseModel):
    """Pydantic model representing a user in the system."""

    id: UUID
    username: str
    email: EmailStr
    created_at: datetime
    has_access: bool = False
    is_onboarded: bool = False
    connection_id: UUID
    updated_at: datetime
    name: Optional[str] = None
    encrypted_connection_provider_data: Optional[str] = None
    share_with_org: bool = False

    class Config:
        from_attributes = True
