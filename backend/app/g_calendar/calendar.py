import logging
import urllib.parse
from typing import Self

import google.auth.exceptions as google_auth_exceptions
import googleapiclient.errors as google_api_errors
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from models import ConnectionHealth, OAuthConfig, OAuthParams
from pydantic import BaseModel, PrivateAttr
from settings import settings
from starlette import status

logger = logging.getLogger(__name__)

AUTH_REQUEST_TIMEOUT_SECONDS = 3


class CalendarConnectionData(BaseModel):
    """Calendar connection data model."""

    access_token: str
    refresh_token: str
    scope: str | None = None
    token_type: str

    _credentials: Credentials | None = PrivateAttr(default=None)

    @classmethod
    def oauth_config(cls) -> OAuthConfig:
        """Get OAuth configuration for Calendar."""
        if not settings.gmail_client_id:
            raise ValueError("Gmail client ID is not set")

        return OAuthConfig(
            endpoint="https://accounts.google.com/o/oauth2/auth",
            params=OAuthParams(
                client_id=settings.gmail_client_id,
                redirect_uri=f"{settings.base_url}/auth",
                additional_params={
                    "response_type": "code",
                    "access_type": "offline",
                    "prompt": "consent",
                    "scope": "https://www.googleapis.com/auth/calendar.readonly https://www.googleapis.com/auth/calendar.events",
                    "include_granted_scopes": "true",
                    "owner": "user",
                },
            ),
        )

    def check_connection_health(self) -> ConnectionHealth:
        """Check if the connection is healthy."""
        credentials = self.get_credentials()

        try:
            if (not credentials.valid) or (
                credentials.expired and credentials.refresh_token
            ):
                error_msg = (
                    "Refreshing expired Calendar credentials in Calendar Data Loader."
                )
                logger.info(error_msg)
                credentials.refresh(Request())

            if not credentials.valid:
                error_msg = "Error getting building Calendar service in Calendar Data Loader - Invalid credentials."
                logger.error(error_msg)
                raise ValueError(error_msg)

            build("calendar", "v3", credentials=credentials)
        except google_auth_exceptions.RefreshError as e:
            error_msg = (
                f"Error refreshing Calendar credentials in Calendar Data Loader: {e}"
            )
            logger.error(error_msg)
            return ConnectionHealth(healthy=False, error=error_msg)
        except google_api_errors.HttpError as e:
            if e.status_code == status.HTTP_401_UNAUTHORIZED:
                error_msg = f"Got error 401 in Calendar connection data. Please check your credentials. {e}"
                logger.error(error_msg)
                return ConnectionHealth(healthy=False, error=error_msg)

        return ConnectionHealth(healthy=True, error=None)

    def refresh(self) -> Self:
        """Refresh the access token using the refresh token."""
        credentials = self.get_credentials()

        if (not credentials.valid) or (
            credentials.expired and credentials.refresh_token
        ):
            error_msg = "Refreshing expired Calendar credentials in Google Calendar Data Loader."
            logger.info(error_msg)
            credentials.refresh(Request())

        if not credentials.valid:
            error_msg = "Error getting building Calendar service in Calendar Data Loader - Invalid credentials."
            logger.error(error_msg)
            raise ValueError(error_msg)

        self.access_token = credentials.token
        self._credentials = credentials
        return self

    def get_credentials(self) -> Credentials:
        """Get the credentials object from the connection data."""
        if not self._credentials:
            info = {
                "token": self.access_token,
                "refresh_token": self.refresh_token,
                "client_id": settings.gmail_client_id,
                "client_secret": settings.gmail_client_secret,
                "token_uri": "https://oauth2.googleapis.com/token",
            }
            self._credentials = Credentials.from_authorized_user_info(info=info)

        return self._credentials

    @classmethod
    def oauth_flow(cls, code: str, code_verifier: str | None = None) -> Self:
        """Get connection data from Calendar API using the oauth code."""
        google_oauth2_endpoint = "https://oauth2.googleapis.com/token"
        headers = {"content-type": "application/x-www-form-urlencoded"}

        client_id = settings.gmail_client_id
        client_secret = settings.gmail_client_secret

        if not client_id or not client_secret:
            err_msg = "Error retrieving Calendar credentials, missing client_id or client_secret."
            raise ValueError(err_msg)

        stack_oauth_redirect_url = settings.base_url
        body = {
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": stack_oauth_redirect_url,
            "grant_type": "authorization_code",
        }

        # encode body as url params
        params: str = urllib.parse.urlencode(body)
        response: requests.Response = requests.post(
            google_oauth2_endpoint,
            headers=headers,
            data=params,
            timeout=AUTH_REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()

        return cls.model_validate_json(response.text)
