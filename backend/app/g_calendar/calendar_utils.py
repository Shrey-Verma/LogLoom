import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from app.g_calendar.calendar import CalendarConnectionData
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

logger = logging.getLogger(__name__)


def get_calendar_credentials(
    connection: CalendarConnectionData | None = None,
) -> Credentials:
    """Get a refreshed Credentials object to manage the authorization of the Calendar API."""
    if not connection:
        raise ValueError("Connection is required")

    return connection.refresh().get_credentials()


def get_calendar_events_for_day(
    credentials: Credentials,
    date: datetime | None = None,
) -> list[dict[str, Any]]:
    """Get calendar events for a specific day.

    Args:
    ----
        credentials: Calendar API credentials
        date: Date to get events for, defaults to today

    Returns:
    -------
        List of calendar events for the specified day
    """
    if not date:
        date = datetime.now(UTC)

    # Set time bounds for the day
    start_time = date.replace(hour=0, minute=0, second=0, microsecond=0)
    end_time = start_time + timedelta(days=1)

    service = build("calendar", "v3", credentials=credentials)

    events_result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=start_time.isoformat(),
            timeMax=end_time.isoformat(),
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )

    return events_result.get("items", [])


def get_calendar_events_for_week(
    credentials: Credentials, start_date: datetime | None = None
) -> list[dict[str, Any]]:
    """Get calendar events for a week starting from the specified date.

    Args:
    ----
        credentials: Calendar API credentials
        start_date: Start date of the week, defaults to today

    Returns:
    -------
        List of calendar events for the specified week
    """
    if not start_date:
        start_date = datetime.now(UTC)

    # Set time bounds for the week
    start_time = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
    end_time = start_time + timedelta(days=7)

    service = build("calendar", "v3", credentials=credentials)

    events_result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=start_time.isoformat(),
            timeMax=end_time.isoformat(),
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )

    return events_result.get("items", [])


def schedule_meeting(
    credentials: Credentials,
    *,
    summary: str,
    start_time: datetime,
    end_time: datetime,
    description: str | None = None,
    attendees: list[str] | None = None,
) -> dict[str, Any]:
    """Schedule a new calendar event/meeting.

    Args:
    ----
        credentials: Calendar API credentials
        summary: Title of the meeting
        start_time: Start time of the meeting
        end_time: End time of the meeting
        description: Optional description of the meeting
        attendees: Optional list of attendee email addresses

    Returns:
    -------
        Created calendar event
    """
    service = build("calendar", "v3", credentials=credentials)

    event = {
        "summary": summary,
        "start": {
            "dateTime": start_time.isoformat(),
            "timeZone": "UTC",
        },
        "end": {
            "dateTime": end_time.isoformat(),
            "timeZone": "UTC",
        },
    }

    if description:
        event["description"] = description

    if attendees:
        event["attendees"] = [{"email": email} for email in attendees]

    return (
        service.events()
        .insert(calendarId="primary", body=event, sendUpdates="all")
        .execute()
    )
