from datetime import datetime, timezone

from pydantic import BaseModel, Field, computed_field


class Message(BaseModel):
    message_id: str
    text_content: str

    created_at: datetime

    type: str = "user"  # "user" or "assistant"


class Conversation(BaseModel):
    conversation_id: str
    user_name: str
    user_profile_picture: str
    last_read_message_id: str | None = None
    messages: list[Message] = Field(default_factory=list)
    composer_display_value: str = ""

    @computed_field
    @property
    def unread_message_count(self) -> int:
        if self.last_read_message_id is None:
            return len(self.messages)

        # sort messages by created_at
        sorted_messages = sorted(
            self.messages,
            key=lambda x: x.created_at.replace(tzinfo=timezone.utc),
        )

        should_count = False
        unread_count = 0
        for message in sorted_messages:
            if message.message_id == self.last_read_message_id:
                should_count = True
                continue

            if should_count and message.type == "user":
                unread_count += 1

        return unread_count


class Task(BaseModel):
    conversation_id: str
    current_prompt: str = ""


class State(BaseModel):
    conversations: list[Conversation]
    task_backlog: list[Task]
    current_task: Task | None = None

    def get_conversation(self, conversation_id: str) -> Conversation | None:
        return next(
            (c for c in self.conversations if c.conversation_id == conversation_id),
            None,
        )
