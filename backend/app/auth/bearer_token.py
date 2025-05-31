from typing import Annotated

from app.auth.supabase.supabase_client import SupabaseClientManager
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from gotrue.helpers import AuthError
from gotrue.types import AuthResponse
from settings import settings
from supabase import AsyncClientOptions

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="token", auto_error=True
)  # Checks that an {"Authorization": "Bearer {token}"} is in the header
AccessToken = Annotated[str, Depends(oauth2_scheme)]


# WARNING: according to https://supabase.com/docs/reference/javascript/auth-getuser?example=get-the-logged-in-user-with-a-custom-access-token-jwt
# It is unsafe to use setSession on the server, and we should always call getUser instead.
# And from: https://github.com/supabase/gotrue-js/blob/9a0298093e98a65969e43e476f24235ff12022e4/src/GoTrueClient.ts#L1166
#   /**
#    * Returns the session, refreshing it if necessary.
#    *
#    * The session returned can be null if the session is not detected which can happen in the event a user
#    * is not signed-in or has logged out.
#    *
#    * **IMPORTANT:** This method loads values directly from the storage attached
#    * to the client. If that storage is based on request cookies for example,
#    * the values in it may not be authentic and therefore it's strongly advised
#    * against using this method and its results in such circumstances. A warning
#    * will be emitted if this is detected. Use {@link #getUser()} instead.
#    */

JWT_PARTS_LENGTH = 3


async def decode_token(
    access_token: AccessToken,
) -> AuthResponse:
    # DO NOT REMOVE THIS LINE: since if the access_token is empty,
    # the supabase_service_role_client.auth.get_user will use the service role jwt token
    if not access_token or access_token == "undefined":  # noqa: S105
        return AuthResponse()

    if len(access_token.split(".")) != JWT_PARTS_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid JWT access token",
            headers={"Authorization": "Bearer"},
        )

    try:
        supabase_client = SupabaseClientManager(
            supabase_url=settings.supabase_url,
            supabase_key=settings.supabase_role_key,
            async_client_options=AsyncClientOptions(
                auto_refresh_token=False,
                persist_session=False,
            ),
        )
        await supabase_client.initialize()
        # THIS IS NOT WORKING FIX IT!
        # response = await supabase_client().auth.get_user(access_token)
        response = await supabase_client.async_client.auth.get_user(access_token)
        print("response", response)

        if not response:
            return AuthResponse()

        return AuthResponse(session=None, user=response.user)
    except AuthError as e:
        print("AuthError", e)
        return AuthResponse()


AuthResponseDep = Annotated[AuthResponse, Depends(decode_token)]
