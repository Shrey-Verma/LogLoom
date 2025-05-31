from datetime import datetime
from typing import Any, Dict, Literal, Optional, Union

from pydantic import BaseModel


class SupabaseUserIdentity(BaseModel):
    id: str
    identity_id: str
    user_id: str
    identity_data: Dict[str, Any]
    provider: str
    created_at: datetime
    last_sign_in_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class SupabaseUserFactor(BaseModel):
    """
    A MFA factor.
    """

    id: str
    """
    ID of the factor.
    """
    friendly_name: Optional[str] = None
    """
    Friendly name of the factor, useful to disambiguate between multiple factors.
    """
    factor_type: Union[Literal["totp", "phone"], str]
    """
    Type of factor. Only `totp` supported with this version but may change in
    future versions.
    """
    status: Literal["verified", "unverified"]
    """
    Factor's status.
    """
    created_at: datetime
    updated_at: datetime


class SupabaseUser(BaseModel):
    id: str
    app_metadata: dict[str, Any]
    user_metadata: dict[str, Any]
    aud: str
    confirmation_sent_at: datetime | None = None
    recovery_sent_at: datetime | None = None
    email_change_sent_at: datetime | None = None
    new_email: str | None = None
    new_phone: str | None = None
    invited_at: datetime | None = None
    action_link: str | None = None
    email: str | None = None
    phone: str | None = None
    created_at: datetime
    confirmed_at: datetime | None = None
    email_confirmed_at: datetime | None = None
    phone_confirmed_at: datetime | None = None
    last_sign_in_at: datetime | None = None
    role: str | None = None
    updated_at: datetime | None = None
    identities: list[SupabaseUserIdentity] | None = None
    is_anonymous: bool = False
    factors: list[SupabaseUserFactor] | None = None
