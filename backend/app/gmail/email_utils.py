import base64
import email
import logging
from datetime import UTC, datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from models import EmailAttachment, GmailMessage, ProcessedEmail

from app.gmail.gmail import GMailConnectionData

logger = logging.getLogger(__name__)

EMAILS_LIMIT = 25


def get_gmail_credentials(
    connection: GMailConnectionData | None = None,
) -> Credentials:
    """Get a refreshed Credentials object to manage the authorization of the Gmail API."""

    if not connection:
        raise ValueError("Connection is required")

    return connection.refresh().get_credentials()


def get_emails_after_date(
    credentials: Credentials,
    date_str: datetime,
    *,
    sent_by_me: bool = False,
    limit: int = EMAILS_LIMIT,
) -> tuple[list[GmailMessage], str]:
    """Retrieve all emails after a specified date from the user's Gmail inbox.

    Args:
    ----
        credentials (Credentials): Dictionary containing the access token and refresh token.
        date_str (datetime): Datetime object to filter emails after.
        limit (int): Maximum number of messages to return.

    Returns:
    -------
        tuple[list[GmailMessage], str]: Tuple containing the list of messages and
            the datetime of the last message in the format 'MM/DD/YYYY, HH:MM:SS'.
    """
    # Ensure date_str is timezone-aware by adding UTC if needed
    if not date_str.tzinfo:
        date_str = date_str.replace(tzinfo=UTC)

    service = build("gmail", "v1", credentials=credentials)

    # Fetch all threads from the inbox that are not drafts
    threads = (
        service.users()
        .threads()
        .list(userId="me", q="in:inbox -in:drafts -in:trash")
        .execute()
        .get("threads", [])
    )

    messages: list[GmailMessage] = []
    last_datetime = None

    for thread in threads:
        tdata = (
            service.users()
            .threads()
            .get(userId="me", id=thread["id"], format="minimal")
            .execute()
        )
        for minimal_message in tdata["messages"]:
            msg_date = datetime.fromtimestamp(
                int(minimal_message["internalDate"]) / 1000, tz=UTC
            )
            msg_labels = minimal_message.get("labelIds", [])
            is_draft = "DRAFT" in msg_labels
            is_trash = "TRASH" in msg_labels
            email_was_sent_by_user = "SENT" in msg_labels

            if (
                (not is_draft)
                and (not is_trash)
                and (msg_date > date_str)
                and (email_was_sent_by_user == sent_by_me)
            ):
                full_message = (
                    service.users()
                    .messages()
                    .get(userId="me", id=minimal_message["id"], format="raw")
                    .execute()
                )
                messages.append(GmailMessage(**full_message, timestamp=msg_date))
                if last_datetime is None or msg_date > last_datetime:
                    last_datetime = msg_date

    if last_datetime:
        last_datetime_str = last_datetime.strftime("%m/%d/%Y, %H:%M:%S")
    elif date_str:
        last_datetime_str = date_str.strftime("%m/%d/%Y, %H:%M:%S")
    else:
        last_datetime_str = datetime.now(UTC).strftime("%m/%d/%Y, %H:%M:%S")

    return messages[:limit], last_datetime_str


def get_email_with_thread(
    credentials: Credentials,
    thread_id: str,
    limit: int = EMAILS_LIMIT,
) -> tuple[list[GmailMessage], str]:
    """Get emails from a specific thread from Gmail API.

    Args:
    ----
        credentials: Gmail API credentials
        thread_id: ID of the thread to fetch
        limit: Maximum number of messages to return

    Returns:
    -------
        tuple[list[GmailMessage], str]: List of messages and last datetime string
    """
    service = build("gmail", "v1", credentials=credentials)

    messages: list[GmailMessage] = []
    last_datetime = None

    # Get the specific thread
    tdata = service.users().threads().get(userId="me", id=thread_id).execute()

    for minimal_message in tdata["messages"]:
        msg_date = datetime.fromtimestamp(
            int(minimal_message["internalDate"]) / 1000, tz=UTC
        )
        msg_labels = minimal_message.get("labelIds", [])
        is_draft = "DRAFT" in msg_labels

        # Get all messages except drafts
        if not is_draft:
            full_message = (
                service.users()
                .messages()
                .get(userId="me", id=minimal_message["id"], format="raw")
                .execute()
            )
            messages.append(GmailMessage(**full_message, timestamp=msg_date))
            if last_datetime is None or msg_date > last_datetime:
                last_datetime = msg_date

    if last_datetime:
        last_datetime_str = last_datetime.strftime("%m/%d/%Y, %H:%M:%S")
    else:
        last_datetime_str = datetime.now(UTC).strftime("%m/%d/%Y, %H:%M:%S")

    return messages[:limit], last_datetime_str


def pre_process_email(
    message: GmailMessage,
    *,
    extract_attachments: bool = True,
) -> ProcessedEmail:
    """Given a Gmail message, extracts and returns the body, sender, recipients, and attachments of the message.

    Args:
    ----
        message (GmailMessage): Gmail API message object.
        extract_attachments (bool, optional): Whether to extract attachments. Defaults to True.

    Returns:
    -------
        ProcessedEmail: Object containing the body, sender, recipients, attachments and timestamp of the message.

    """
    # Get the payload of the message
    raw_email_as_bytes = base64.urlsafe_b64decode(message.raw)
    email_object = email.message_from_bytes(raw_email_as_bytes)

    # Initialize empty strings to store the body and the sender of the message
    sender = email_object["From"] or ""
    recipients = email_object["To"] or ""
    attachments: list[EmailAttachment] = []
    body = ""

    # Get the body of the message
    for part in email_object.walk():
        content_type = part.get_content_type()

        # Skip attachments when extracting the body
        filename = part.get_filename()
        if filename and extract_attachments:
            attachment_content = part.get_payload(decode=True)
            attachments.append(
                EmailAttachment(name=filename, content=attachment_content)  # type: ignore
            )
        if content_type == "text/plain":
            text = part.get_payload(decode=False)
            body = str(text)
        if content_type == "text/html" and not body:
            html = part.get_payload(decode=False)
            body = str(html)

    return ProcessedEmail(
        body=body,
        sender=sender,
        recipients=recipients,
        subject=email_object["Subject"],
        attachments=attachments,
        timestamp=message.timestamp,
    )


def reply_email(
    *,
    credentials: Credentials,
    to: str,
    body: str,
    thread_id: str,
    external_email_id: str,
) -> None:
    """Reply to a specific email message within a thread."""
    service = build("gmail", "v1", credentials=credentials)

    # Fetch the original message to get headers for threading
    original_message_metadata = (
        service.users()
        .messages()
        .get(
            userId="me",
            id=external_email_id,
            format="metadata",
            metadataHeaders=["Subject", "Message-ID", "References"],
        )
        .execute()
    )
    original_headers = {
        header["name"]: header["value"]
        for header in original_message_metadata["payload"]["headers"]
    }

    original_subject = original_headers.get("Subject", "")
    original_message_id = original_headers.get("Message-ID")
    references = original_headers.get("References")

    # Construct the reply message
    message = MIMEMultipart()
    message["to"] = to
    # Prepend "Re: " if not already present
    message["subject"] = (
        original_subject
        if original_subject.lower().startswith("re:")
        else f"Re: {original_subject}"
    )

    # Set headers for correct threading
    if original_message_id:
        message["In-Reply-To"] = original_message_id
    if references:
        message["References"] = f"{references} {original_message_id}"
    elif original_message_id:
        message["References"] = original_message_id

    message.attach(MIMEText(body, "plain"))

    # Encode the message and include the threadId
    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
    body_payload = {"raw": raw_message, "threadId": thread_id}

    service.users().messages().send(userId="me", body=body_payload).execute()
    logger.info(f"Replied to email thread {thread_id}, message {external_email_id}")


def send_email(
    *,
    credentials: Credentials,
    to: str,
    subject: str,
    body: str,
) -> None:
    """Send an email."""
    service = build("gmail", "v1", credentials=credentials)
    message = MIMEMultipart()
    message["to"] = to
    message["subject"] = subject
    message.attach(MIMEText(body, "plain"))
    service.users().messages().send(userId="me", body=message.as_string()).execute()
