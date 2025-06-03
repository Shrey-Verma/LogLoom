from datetime import datetime
from typing import Any, NamedTuple
from uuid import UUID

from pydantic import BaseModel


class OAuthParams(BaseModel):
    """Base data model for all OAuth parameters."""

    client_id: str
    redirect_uri: str
    additional_params: dict[str, Any] = {}

    def model_dump(self, *args, **kwargs) -> dict[str, Any]:  # noqa: ANN002, ANN003
        """Override model_dump to merge additional_params with base params."""
        base_dict = super().model_dump(*args, **kwargs)
        del base_dict["additional_params"]  # Remove additional_params from the base dict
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


class UserConnection(BaseModel):
    """Model representing a connection to a service."""

    id: UUID
    user_id: UUID
    name: str
    connection_provider: str
    provider_data: dict[str, Any]
    created_at: datetime | None = None
    updated_at: datetime | None = None
