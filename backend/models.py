from datetime import datetime
from typing import Any, NamedTuple

from pydantic import BaseModel


class Task(BaseModel):
    conversation_id: str
    current_prompt: str = ""


class State(BaseModel):
    task_backlog: list[Task]
    current_task: Task | None = None


class OAuthParams(BaseModel):
    """Base data model for all OAuth parameters."""

    client_id: str
    redirect_uri: str
    additional_params: dict[str, Any] = {}

    def model_dump(self, *args, **kwargs) -> dict[str, Any]:  # noqa: ANN002, ANN003
        """Override model_dump to merge additional_params with base params."""
        base_dict = super().model_dump(*args, **kwargs)
        del base_dict[
            "additional_params"
        ]  # Remove additional_params from the base dict
        return {
            **base_dict,
            **self.additional_params,
        }  # Merge base params with additional params


class OAuthConfig(BaseModel):
    """Base data model for all OAuth connections."""

    endpoint: str
    params: OAuthParams | dict[str, Any]


class ConnectionHealth(NamedTuple):
    """Named tuple for connection health."""

    healthy: bool
    error: str | None = None


class GmailMessage(BaseModel):
    """TypedDict for Gmail messages."""

    id: str
    threadId: str
    labelIds: list[str]
    sizeEstimate: int
    raw: str
    historyId: str
    internalDate: str
    timestamp: datetime


class EmailAttachment(BaseModel):
    """TypedDict for Gmail attachments."""

    name: str
    content: bytes


class ProcessedEmail(BaseModel):
    """Processed email object."""

    subject: str
    body: str
    sender: str
    recipients: str
    attachments: list[EmailAttachment]
    timestamp: datetime
