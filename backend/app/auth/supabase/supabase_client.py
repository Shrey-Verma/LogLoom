# Client for interacting with Supabase services
from functools import lru_cache
from typing import Annotated

from storage3.constants import DEFAULT_TIMEOUT as DEFAULT_STORAGE_CLIENT_TIMEOUT
from supabase._async.client import AsyncClient
from supabase._async.client import create_client as create_async_client
from supabase.lib.client_options import AsyncClientOptions

from settings import settings

AsyncSupabaseClient = Annotated[AsyncClient, "An asynchronous Supabase client"]


class SupabaseClientManager:
    def __init__(
        self,
        supabase_url: str,
        supabase_key: str,
        async_client_options: AsyncClientOptions | None = None,
    ) -> None:
        self._supabase_url = supabase_url
        self._supabase_key = supabase_key
        self._async_client: AsyncSupabaseClient | None = None
        self._default_async_client_options = AsyncClientOptions(
            postgrest_client_timeout=DEFAULT_STORAGE_CLIENT_TIMEOUT,
            storage_client_timeout=DEFAULT_STORAGE_CLIENT_TIMEOUT,
            auto_refresh_token=True,
            persist_session=True,
        )
        self._async_client_options: AsyncClientOptions = (
            async_client_options or self._default_async_client_options
        )

    async def initialize(
        self,
    ) -> None:
        self._async_client = await create_async_client(
            supabase_url=self._supabase_url,
            supabase_key=self._supabase_key,
            options=self._async_client_options,
        )

    @property
    def async_client(self) -> AsyncSupabaseClient:
        error_msg = (
            "You must initialize the async client before accessing it. "
            "Call `SupabaseClientManager.initialize()` first."
        )
        if not self._async_client:
            raise ValueError(error_msg)
        return self._async_client

    @property
    def async_client_options(self) -> AsyncClientOptions:
        if not self._async_client_options:
            raise ValueError(
                "You must initialize the async client before accessing its options. "
                "Hint: Call `SupabaseClientManager.initialize()` first."
            )
        return self._async_client_options


@lru_cache
def get_sb_service_role_manager() -> SupabaseClientManager:
    return SupabaseClientManager(
        supabase_url=settings.supabase_url,
        supabase_key=settings.supabase_role_key,
        async_client_options=AsyncClientOptions(
            auto_refresh_token=False,
            persist_session=False,
        ),
    )


@lru_cache
def get_sb_anon_role_manager() -> SupabaseClientManager:
    return SupabaseClientManager(
        supabase_url=settings.supabase_url,
        supabase_key=settings.supabase_anon_key,
    )


# TODO: THE SERVICE ROLE CLIENTS SHOULD NOT BE USED, instead, the anon role clients should...
# Since the service_role client is way too powerful and can bypass RLS
# Instead, depending on the user's access_token, we should use a client that has limited permissions
# for most, if not all, operations
# WARNING: this is a service role client that can bypass RLS and should only be used for admin operations
sb_service_role = get_sb_service_role_manager()
sb_anon_role = get_sb_anon_role_manager()


def supabase_client() -> AsyncSupabaseClient:
    return sb_service_role.async_client


def supabase_auth() -> AsyncSupabaseClient:
    return sb_anon_role.async_client
