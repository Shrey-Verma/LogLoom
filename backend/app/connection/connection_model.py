from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class Connection(BaseModel):
    """Pydantic model representing a connection in the system."""

    id: UUID
    name: str
    connection_provider: str
    encrypted_connection_provider_data: str
    created_at: datetime
    updated_at: datetime
    user_id: UUID

    class Config:
        from_attributes = True
