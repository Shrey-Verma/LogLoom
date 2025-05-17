import asyncio
import datetime
import random
import uuid

from models import Conversation, Message, Task
from pydantic_ai import Agent
from pydantic_ai.messages import (
    ModelRequest,
    ModelResponse,
    SystemPromptPart,
    TextPart,
    UserPromptPart,
)
from pydantic_ai.models.openai import OpenAIModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.settings import ModelSettings
from service import StateRepository
from settings import settings
from whatsapp import generate_consistent_username

created_conversations = []


async def add_new_message(conversation: Conversation | None = None):
    """Add a new message to the conversation"""

    system_prompt = """Do the following: 1) Pick a random conversation topic, 2) Generate a random message on the topic. Only return the final message, nothing else."""

    user_prompt = """Generate a new message"""

    agent = Agent(
        model=OpenAIModel(
            "gpt-4o-mini",  # Added model_name parameter
            provider=OpenAIProvider(
                api_key=settings.groq_api_key,
            ),
        ),
        system_prompt=system_prompt,
        model_settings=ModelSettings(
            temperature=0.5,
        ),
    )

    if conversation is None:
        conversation_id = f"+1{random.randint(1000000000, 9999999999)}"
        created_conversations.append(conversation_id)
        conversation = Conversation(
            conversation_id=conversation_id,
            user_profile_picture="",
            messages=[],
            user_name=generate_consistent_username(
                str(uuid.uuid4())
            ),  # Convert UUID to string
        )

    repository = StateRepository()
    state = await repository.read_state()

    message_history = []
    if conversation and conversation.messages:
        # Convert existing messages to PydanticAI message format
        message_history = []

        # Add initial system prompt
        message_history.append(
            ModelRequest(
                parts=[
                    SystemPromptPart(
                        content=system_prompt,
                        dynamic_ref=None,
                        part_kind="system-prompt",
                    )
                ],
                kind="request",
            )
        )

        # Add conversation history
        for msg in conversation.messages:
            if msg.type == "user":
                message_history.append(
                    ModelRequest(
                        parts=[
                            UserPromptPart(
                                content=msg.text_content,
                                timestamp=msg.created_at,
                                part_kind="user-prompt",
                            )
                        ],
                        kind="request",
                    )
                )
            else:  # assistant message
                message_history.append(
                    ModelResponse(
                        parts=[
                            TextPart(
                                content=msg.text_content,
                                part_kind="text",
                            )
                        ],
                        model_name="gpt-4o-mini",
                        timestamp=msg.created_at,
                        kind="response",
                    )
                )

    result = await agent.run(
        user_prompt, message_history=message_history if message_history else None
    )

    message_id = str(uuid.uuid4())
    conversation.messages.append(
        Message(
            message_id=message_id,
            type="user",
            text_content=result.data,
            created_at=datetime.datetime.now(tz=datetime.timezone.utc),
        )
    )

    state.conversations.insert(0, conversation)
    state.task_backlog.append(
        Task(
            conversation_id=conversation.conversation_id,
        )
    )
    await repository.write_state(state)

    return result.data


# Create a semaphore to control concurrent access to state
semaphore = asyncio.Semaphore(1)


async def task_wrapper():
    print("Starting task")
    try:
        async with semaphore:
            repository = StateRepository()
            state = await repository.read_state()

            # Randomly select and remove a conversation
            if state.conversations and random.random() < 0.5:
                idx = random.randint(0, len(state.conversations) - 1)
                conversation = state.conversations.pop(idx)
                await repository.write_state(state)

                return await add_new_message(conversation)
            else:
                return await add_new_message()

    except Exception as e:
        print(f"Error in task: {e}")
        raise


async def main():
    NUM_MESSAGES = 50
    messages_processed = 0

    while messages_processed < NUM_MESSAGES:
        # Randomly choose how many tasks to run in parallel (1-5)
        parallel_tasks = random.randint(1, 5)
        # Ensure we don't exceed total number of messages
        parallel_tasks = min(parallel_tasks, NUM_MESSAGES - messages_processed)

        # Run the chosen number of tasks in parallel using asyncio
        tasks = [task_wrapper() for _ in range(parallel_tasks)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, Exception):
                print(f"Task failed: {result}")
            else:
                print(result)

        messages_processed += parallel_tasks

        # Sleep between batches
        if messages_processed < NUM_MESSAGES:
            await asyncio.sleep(random.randint(10, 20))


if __name__ == "__main__":
    asyncio.run(main())
