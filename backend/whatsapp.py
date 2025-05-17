import uuid
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Form,
    HTTPException,
    Request,
    UploadFile,
)
from models import Conversation, Message, Task
from pydantic import BaseModel
from service import StateRepository
from settings import settings
from starlette.datastructures import UploadFile
from twilio.rest import Client

# Create a router instead of a FastAPI app
router = APIRouter()


# Input/output code
class Twilio:
    def __init__(self, twilio_sid: str, twilio_api_key: str) -> None:
        # Twilio credentials
        # TODO: are these the correct params?
        self.twilio_client = Client(
            account_sid=twilio_sid, username=twilio_sid, password=twilio_api_key
        )

    async def listen(self, request: Request) -> dict[str, str | UploadFile]:
        # Validate the request
        content_type = request.headers.get("Content-Type")
        if content_type not in [
            "application/json",
            "application/x-www-form-urlencoded",
        ]:
            raise HTTPException(status_code=415, detail="Unsupported Media Type")

        # Extract the incoming message data based on the content type
        if content_type == "application/json":
            data = await request.json()
            message = data["Body"]
            sender = data["From"]
        else:  # content_type == "application/x-www-form-urlencoded"
            form_data = await request.form()
            message = form_data["Body"]
            sender = form_data["From"]

        return {"message": message, "sender": sender}

    def send(self, message: str, from_: str, to: str) -> None:
        try:
            self.twilio_client.messages.create(from_=from_, to=to, body=message)
        except Exception as e:
            print(f"Error sending message: {e}")


def generate_consistent_username(sender: str) -> str:
    # Use the sender's number as seed to always generate the same username for the same sender
    import hashlib

    # Return specific username for known sender
    if sender == "+34678465080":
        return "Toni Lopez"
    if sender == "+34672008882":
        return "Manu"
    if sender == "+15104993439":
        return "Kai"

    # Create hash from sender number
    hash_object = hashlib.md5(sender.encode())
    hash_hex = hash_object.hexdigest()

    # Use first 8 chars of hash as consistent random seed
    import random

    random.seed(int(hash_hex[:8], 16))

    # List of adjectives and nouns to create username from
    adjectives = ["Happy", "Clever", "Brave", "Wise", "Swift", "Bright", "Kind", "Bold"]
    nouns = ["Panda", "Tiger", "Eagle", "Dolphin", "Fox", "Wolf", "Bear", "Lion"]

    # Consistently select adjective and noun based on seeded random
    username = f"{random.choice(adjectives)}{random.choice(nouns)}"

    # Reset random seed to not affect other random operations
    random.seed()

    return username


@router.get("/whatsapp/clear")
async def clear_state() -> str:
    repository = StateRepository()
    await repository.remove_everything()
    return "cleared"


class NewRequest(BaseModel):
    conversation_id: str
    message: str


@router.post("/whatsapp/write")
async def write_to_conversation(
    request: NewRequest,
) -> str:
    repository = StateRepository()
    state = await repository.read_state()

    # Find the conversation with matching ID
    conversation = None
    conversation_index = 0
    for i, conv in enumerate(state.conversations):
        if conv.conversation_id == request.conversation_id:
            conversation = conv
            conversation_index = i
            break

    if conversation is None:
        return "conversation not found"

    message_id = str(uuid.uuid4())
    conversation.messages.append(
        Message(
            message_id=message_id,
            text_content=request.message,
            created_at=datetime.now(tz=timezone.utc),
            type="assistant",
        )
    )

    # Set the last read message to the message we just sent
    conversation.last_read_message_id = message_id

    state.conversations[conversation_index] = conversation
    await repository.write_state(state)

    send_twilio_message(
        messages=request.message,
        to_=request.conversation_id,
    )
    return "ok"


@router.post("/whatsapp")
async def twilio_endpoint(
    From: str = Form(...),  # noqa: N803
    To: str = Form(...),  # noqa: N803
    Body: str = Form(...),  # noqa: N803
) -> str:
    repository = StateRepository()
    state = await repository.read_state()

    From = From.replace("whatsapp:", "")

    # Find the conversation with matching ID
    conversation = None
    for i, conv in enumerate(state.conversations):
        if conv.conversation_id == From:
            conversation = conv
            state.conversations.pop(i)
            break

    if conversation is None:
        conversation = Conversation(
            conversation_id=From,
            messages=[],
            last_read_message_id=None,
            user_name=generate_consistent_username(From),
            user_profile_picture="",
        )

    message_id = str(uuid.uuid4())
    conversation.messages.append(
        Message(
            message_id=message_id,
            text_content=Body,
            created_at=datetime.now(tz=timezone.utc),
        )
    )

    state.conversations.insert(0, conversation)

    # 1) Is this conversation already in the task backlog?
    # - If not, create a new task.
    if not any(task.conversation_id == From for task in state.task_backlog):
        # 2) Create a new task.
        state.task_backlog.append(
            Task(
                conversation_id=From,
            )
        )

    await repository.write_state(state)

    return "thanks"


class MarkReadRequest(BaseModel):
    conversation_id: str


@router.post("/whatsapp/mark-read")
async def mark_all_as_read(request: MarkReadRequest) -> dict[str, str]:
    repository = StateRepository()
    state = await repository.read_state()

    # Find the conversation with matching ID
    conversation = None
    conversation_index = -1
    for i, conv in enumerate(state.conversations):
        if conv.conversation_id == request.conversation_id:
            conversation = conv
            conversation_index = i
            break

    if conversation is None:
        return {"status": "error", "message": "Conversation not found"}

    # If there are no messages, nothing to mark as read
    if not conversation.messages:
        return {"status": "ok", "message": "No messages to mark as read"}

    # Sort messages by created_at to find the most recent one
    sorted_messages = sorted(
        conversation.messages,
        key=lambda x: x.created_at.replace(tzinfo=timezone.utc),
    )

    if sorted_messages:
        # Update the last_read_message_id to the most recent message
        conversation.last_read_message_id = sorted_messages[-1].message_id

        # Update the conversation in the state
        state.conversations[conversation_index] = conversation
        await repository.write_state(state)

        return {"status": "ok", "message": "All messages marked as read"}

    return {"status": "ok", "message": "No messages to mark as read"}


def send_twilio_message(messages: str, to_: str) -> None:
    twilio = Twilio(
        twilio_api_key=settings.twilio_auth_token,
        twilio_sid=settings.twilio_account_sid,
    )
    twilio.send(
        message=messages, from_=settings.twilio_phone_number, to=f"whatsapp:{to_}"
    )


# Export the router instead of the app
