from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr


class EmailAttachment(BaseModel):
    """TypedDict for Gmail attachments."""

    name: str
    content: bytes


class Email(BaseModel):
    """Pydantic model representing an email in the system."""

    id: UUID
    user_id: UUID
    external_id: str
    subject: str
    body: str
    sender: EmailStr
    label_ids: str
    recipients: list[EmailStr]
    thread_id: str
    created_at: datetime
    is_read: bool = False
    is_archived: bool = False
    is_deleted: bool = False
    history_id: str | None = None
    attachments: list[EmailAttachment] = []
    size_estimate: int | None = None
