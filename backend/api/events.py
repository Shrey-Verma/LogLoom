"""life span events."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from ..app.auth.supabase.supabase_client import (
    sb_anon_role,
    sb_service_role,
)
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[dict[str, Any], None]:
    try:
        # Runs on startup
        logging.info("Lifespan Startup...")

        ########## Clients ############
        # Sentry Client
        # init_sentry_fastapi()

        # Supabase Clients
        await sb_anon_role.initialize()
        await sb_service_role.initialize()
        ###############################

        # NOTE: We don't really use these, instead we use Singletons, saves a ton of code...
        # Things added in this dict can be accessed on a per-endpoint basis
        # using request.state, e.g. request.state.sync_supabase_service_role_client
        yield {
            # Supabase Clients
            "async_supabase_anon_role_client": sb_anon_role.async_client,
            "async_supabase_service_role_client": sb_service_role.async_client,
        }
    finally:
        # Runs on shutdown
        logging.info("Lifespan Shutdown...")

        ########## Clients ############

        ###############################
