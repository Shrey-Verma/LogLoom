from datetime import UTC, datetime
from uuid import UUID

from app.auth.supabase.supabase_user import SupabaseUser
from app.users.user_model import User


def map_supabase_user_to_user(supabase_user: SupabaseUser) -> User:
    """Map a SupabaseUser to a User model.

    Args:
        supabase_user: The SupabaseUser object from auth.users table
        connection_id: The connection ID to assign to the user

    Returns:
        User: Mapped User object

    """
    # Extract name from user_metadata if available
    name = supabase_user.user_metadata.get("name") if supabase_user.user_metadata else None

    return User(
        id=UUID(supabase_user.id),
        email=supabase_user.email or "email@email.com",
        created_at=supabase_user.created_at,
        has_access=True,
        is_onboarded=False,
        updated_at=supabase_user.updated_at or datetime.now(tz=UTC),
        name=name,
        avatar=supabase_user.user_metadata.get("avatar"),
    )
