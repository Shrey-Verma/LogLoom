from datetime import datetime
from uuid import UUID

from app.auth.supabase.supabase_user import SupabaseUser
from app.users.user_model import User


def map_supabase_user_to_user(supabase_user: SupabaseUser) -> User:
    """
    Maps a SupabaseUser to a User model.

    Args:
        supabase_user: The SupabaseUser object from auth.users table
        connection_id: The connection ID to assign to the user

    Returns:
        User: Mapped User object
    """
    # Extract username from email or user_metadata
    username = (
        supabase_user.email.split("@")[0] if supabase_user.email else supabase_user.id
    )

    # Extract name from user_metadata if available
    name = (
        supabase_user.user_metadata.get("name") if supabase_user.user_metadata else None
    )

    return User(
        id=UUID(supabase_user.id),
        username=username,
        email=supabase_user.email or "email@email.com",
        created_at=supabase_user.created_at,
        has_access=True,
        is_onboarded=False,
        connection_id=None,
        updated_at=supabase_user.updated_at or datetime.utcnow(),
        name=name,
        encrypted_connection_provider_data=None,
        share_with_org=False,
    )
