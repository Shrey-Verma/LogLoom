from app.auth.user_profile import UserAuthProfileDep


def authenticate(user: UserAuthProfileDep) -> None:
    """Secures API call: checks that user is valid in supabase."""
    # TODO: if user.is_anonymous then 401 error
    return None
