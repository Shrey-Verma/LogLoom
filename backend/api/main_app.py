import asyncio
import logging
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Annotated, Any
from uuid import UUID, uuid4

from app.auth.authenticate import authenticate
from app.connection.connection_repository import ConnectionRepository
from app.data.redis import AsyncRedis
from app.emails.email_model import Email
from app.emails.email_repository import EmailRepository
from app.g_calendar.calendar import CalendarConnectionData
from app.g_calendar.calendar_utils import (
    get_calendar_credentials,
    get_calendar_events_for_day,
    get_calendar_events_for_week,
    schedule_meeting,
)
from app.gmail.email_utils import (
    get_email_with_thread,
    get_emails_after_date,
    get_gmail_credentials,
    pre_process_email,
    reply_email,
)
from app.gmail.gmail import GMailConnectionData
from app.users.user_repository import UserRepository
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from motor.core import AgnosticClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel
from settings import settings

from backend.app.auth.user_profile import UserAuthProfileDep
from backend.app.emails.email_cache import EmailRedisCache

router = APIRouter(
    prefix="",
    tags=["api"],
    include_in_schema=True,
    dependencies=[Depends(authenticate)],
)
logger = logging.getLogger(__name__)


@lru_cache()
def init_email_repository() -> EmailRepository:
    return EmailRepository()


@lru_cache()
def init_user_repository() -> UserRepository:
    return UserRepository()


@lru_cache()
def init_connection_repository() -> ConnectionRepository:
    return ConnectionRepository()


ConnectionRepositoryDep = Annotated[
    ConnectionRepository, Depends(init_connection_repository)
]
UserRepositoryDep = Annotated[UserRepository, Depends(init_user_repository)]
EmailRepositoryDep = Annotated[EmailRepository, Depends(init_email_repository)]


calendar_connection = CalendarConnectionData(
    access_token="...",
    refresh_token="...",
    token_type="Bearer",
    scope="https://www.googleapis.com/auth/calendar.events https://www.googleapis.com/auth/calendar.readonly https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/gmail.compose https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/spreadsheets openid",
)

gmail_connection = GMailConnectionData(
    access_token="...",
    refresh_token="...",
    token_type="Bearer",
    scope="https://www.googleapis.com/auth/gmail.readonly",
)


@lru_cache()
def init_async_mongo_client() -> AgnosticClient:
    async_mongo_client = AsyncIOMotorClient(settings.mongodb_uri)
    async_mongo_client.get_io_loop = asyncio.get_event_loop
    return async_mongo_client


@lru_cache()
def init_redis_client() -> EmailRedisCache:
    redis_client = AsyncRedis.from_url(settings.redis_url)
    return EmailRedisCache(redis_client)


redis_cache = init_redis_client()
global_emails = {}


@router.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello, World!"}


@router.post("/gmail/{id}")
async def get_email(id: str) -> list:
    g_connection = GMailConnectionData.model_validate(gmail_connection)
    credentials = get_gmail_credentials(g_connection)
    messages, _ = get_email_with_thread(credentials, id)
    return [pre_process_email(message).model_dump() for message in messages]


class Unread(BaseModel):
    emails: list[Email]
    count: int


@router.post("/email/unread")
async def get_unread_emails(
    user: UserAuthProfileDep, email_repository: EmailRepositoryDep, last_hours: int = 12
) -> Unread:
    last_date = datetime.now() - timedelta(hours=last_hours)
    emails = await email_repository.get_user_emails(user.id, last_date)

    if not emails:
        return Unread(emails=[], count=0)

    # Filter for unread emails
    unread_emails = [
        email for email in emails if "UNREAD" in email.label_ids.split(",")
    ]
    return Unread(emails=unread_emails, count=len(unread_emails))


@router.post("/email/last/{last_hours}")
async def get_last_emails(user: UserAuthProfileDep, last_hours: int = 12) -> list:
    last_date = datetime.now() - timedelta(hours=last_hours)
    emails = await redis_cache.get_all_sorted_until_date(user.id, last_date)

    if not emails:
        raise HTTPException(status_code=404, detail="No emails found")

    return emails


class DayMeetings(BaseModel):
    meetings: list[dict[str, Any]]
    count: int


@router.post("/calendar/today")
async def get_today_meetings(user: UserAuthProfileDep) -> DayMeetings:
    connection = CalendarConnectionData.model_validate(calendar_connection)
    credentials = get_calendar_credentials(connection)

    meetings = get_calendar_events_for_day(credentials)
    return DayMeetings(meetings=meetings, count=len(meetings))


@router.post("/calendar/week")
async def get_week_meetings(user: UserAuthProfileDep) -> DayMeetings:
    connection = CalendarConnectionData.model_validate(calendar_connection)
    credentials = get_calendar_credentials(connection)

    meetings = get_calendar_events_for_week(credentials)
    return DayMeetings(meetings=meetings, count=len(meetings))


class ScheduleMeetingRequest(BaseModel):
    meeting_title: str
    start_time: datetime
    end_time: datetime
    description: str | None = None
    attendees: list[str]


@router.post("/calendar/schedule")
async def schedule_calendar_meeting(
    user: UserAuthProfileDep, meeting_request: ScheduleMeetingRequest
) -> dict[str, Any]:
    connection = CalendarConnectionData.model_validate(calendar_connection)
    credentials = get_calendar_credentials(connection)

    try:
        meeting = schedule_meeting(
            credentials,
            summary=meeting_request.meeting_title,
            start_time=meeting_request.start_time,
            end_time=meeting_request.end_time,
            description=meeting_request.description,
            attendees=meeting_request.attendees,
        )
        return meeting
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ReplyEmailRequest(BaseModel):
    email_id: str
    reply_text: str
    draft: bool = False


@router.post("/email/{connection_id}/reply")
async def reply_to_email(
    connection_id: UUID,
    user: UserAuthProfileDep,
    reply_email_request: ReplyEmailRequest,
    connection_repository: ConnectionRepositoryDep,
) -> dict[str, str]:
    connection = await connection_repository.get_connection(connection_id)
    if not connection:
        raise HTTPException(status_code=404, detail="Connection not found")

    # TODO: GET THE CREDENTIALS FORM THE CONNECTION
    # TODO: Get the GmailConnectionData from the connection

    g_connection = GMailConnectionData.model_validate(gmail_connection)
    credentials = get_gmail_credentials(g_connection)

    # Get original email to extract thread ID and subject
    original_email = await redis_cache.get(
        redis_cache.get_email_key(user.id, reply_email_request.email_id)
    )
    if not original_email:
        raise HTTPException(status_code=404, detail="Email not found")

    try:
        reply_email(
            credentials=credentials,
            to=original_email.sender,
            body=reply_email_request.reply_text,
            thread_id=original_email.thread_id,
            external_email_id=original_email.external_id,
        )
        return {"status": "success", "message": "Reply sent"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/webhook/gmail/{connection_id}")
async def gmail_poll_webhook(
    connection_id: UUID,
    user: UserAuthProfileDep,
    connection_repository: ConnectionRepositoryDep,
    sent_by_me: bool = False,
) -> list:
    try:
        connection = await connection_repository.get_connection(connection_id)
        if not connection:
            raise HTTPException(status_code=404, detail="Connection not found")

        # TODO:  GET THE CREDENTIALS FORM THE CONNECTION
        # TODO:  Get the GmailConnectionData from the connection

        last_date = datetime.now() - timedelta(days=1)
        g_connection = GMailConnectionData.model_validate(gmail_connection)
        credentials = get_gmail_credentials(g_connection)

        new_emails, new_date = get_emails_after_date(
            credentials, last_date, sent_by_me=sent_by_me, limit=400
        )

        logger.info("New emails: %s, last date: %s", len(new_emails), new_date)

        responses = []

        for email in new_emails:
            try:
                processed_email = pre_process_email(
                    message=email, extract_attachments=True
                )
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
                ) from e

            # use the threadId to setup the memory for the flow if available, otherwise use
            # the sender email as a fallback, which is not ideal.
            email.raw = ""
            processed_email.attachments = []

            full_email = Email(
                id=uuid4(),
                user_id=user.id,
                external_id=email.id,
                subject=processed_email.subject,
                body=processed_email.body,
                sender=processed_email.sender,
                recipients=processed_email.recipients.split(","),
                attachments=[],
                created_at=processed_email.timestamp,
                thread_id=email.threadId,
                label_ids=",".join(email.labelIds),
                history_id=email.historyId,
                size_estimate=email.sizeEstimate,
            )

            # Save the email in Redis cache
            await redis_cache.set_email_key(user.id, full_email)

            responses.append(full_email)

            if id in global_emails:
                global_emails[id].append(full_email)
            else:
                global_emails[id] = [full_email]

        return responses
    except HTTPException as e:
        logger.exception("Error while processing gmail webhook: %s", e.__repr__())
        raise e
    except Exception as e:
        logger.exception("Error while processing gmail webhook: %s", e.__repr__())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=e.__repr__()
        ) from e


# if __name__ == "__main__":
#    uvicorn.run(app, host="0.0.0.0", port=9999)

# python -m debugpy --listen 0.0.0.0:8888 --wait-for-client -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload --timeout-graceful-shutdown 3
