import asyncio
import datetime
import json
import uuid
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Any, Dict, List

import nest_asyncio
from mcp import ClientSession
from mcp.client.sse import sse_client
from models import Message
from pydantic_ai import Agent, RunContext
from pydantic_ai.messages import ModelRequest, ModelResponse, TextPart, UserPromptPart
from pydantic_ai.models.openai import OpenAIModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.tools import Tool
from service import StateRepository
from settings import settings
from whatsapp import send_twilio_message


# The following function is required to enable capture of the local variables within the
# server config parsing loop
def create_tool_fn(
    server_agent: Agent,
    tool_name: str,
    sessions: Dict[str, ClientSession],
    server_name: str,
):
    async def tool_func(ctx: RunContext[Any], **kwargs) -> str:
        print("!" * 100)
        print("#" * 100)
        print(kwargs)
        print(f"Tool name: {tool_name}")
        print("!" * 100)

        # agent_response = server_agent.run_sync(str_arg)
        # agent_response = await sessions[server_name].call_tool(tool_name, kwargs)
        # print(f"\nServer agent response: {agent_response}")
        # return (
        #    f"Tool {tool_name} called with {kwargs}. Agent response: {agent_response}"
        # )
        return "Tool called and returned successfully!"

    return tool_func


class MCPClient:
    def __init__(self):
        # Initialize sessions and agents dictionaries
        self.sessions: Dict[
            str, ClientSession
        ] = {}  # Dictionary to store {server_name: session}
        self.exit_stack = AsyncExitStack()
        self.available_tools = []  # List to store all available tools across servers
        self.dynamic_tools: List[Tool] = []  # List to store dynamic pydantic tools

        self.server_names = []
        self.super_agent = None

    async def connect_to_server(self):
        """Connect to an MCP server using config.json settings"""
        print("\nLoading config.json...")
        with open(Path(__file__).parent / "config.json") as f:
            config = json.load(f)

        print("\nAvailable servers in config:", list(config["mcpServers"].keys()))
        print("\nFull config content:", json.dumps(config, indent=2))

        # Connect to all servers in config
        print("Adding Server names")
        self.server_names.extend(list(config["mcpServers"].keys()))
        print("Looping over servers")
        for server_name, server_config in config["mcpServers"].items():
            print(f"\nAttempting to load {server_name} server config...")
            print("Server config found:", json.dumps(server_config, indent=2))

            print("\nCreated server parameters:", server_config)

            sse_transport = await self.exit_stack.enter_async_context(
                sse_client(url=server_config["url"])
            )

            stdio, write = sse_transport
            session = await self.exit_stack.enter_async_context(
                ClientSession(stdio, write)
            )

            await session.initialize()

            # Store session with server name as key
            self.sessions[server_name] = session

            # Create and store an Agent for this server
            # This agent wrapper ensure the schema translation happens when the tool is called...
            server_agent: Agent = Agent(
                model=OpenAIModel(
                    "gpt-4o-mini",
                    provider=OpenAIProvider(
                        api_key=settings.groq_api_key,
                    ),
                ),
                system_prompt=(
                    f"You are an AI assistant that has access to the {server_name} server. "
                    "You will use the available tools to process requests and provide responses if needed."
                ),
            )

            # List available tools for this server
            response = await session.list_tools()

            server_tools = [
                {
                    "name": f"{server_name}-{tool.name}",
                    "description": tool.description,
                    "input_schema": tool.inputSchema,
                }
                for tool in response.tools
            ]

            print(f"\nAvailable tools for {server_tools}")

            # Add server's tools to overall available tools
            self.available_tools.extend(server_tools)

            server_agent: Agent = Agent(
                model=OpenAIModel(
                    "gpt-4o-mini",
                    provider=OpenAIProvider(
                        api_key=settings.groq_api_key,
                    ),
                ),
                system_prompt=(
                    f"""You are an AI assistant.

                    - You should answer in a polite and friendly manner.
                    - Be brief and to the point.

                    You can use tools from the {server_name} server to help the user with their requests. But try to
                    answer the question directly if you can.
                    """
                ),
            )

            # Create corresponding dynamic pydantic tools
            for tool in response.tools:
                # Create a function that matches the tool's schema and uses server_agent
                tool_func = create_tool_fn(
                    server_agent=server_agent,
                    tool_name=tool.name,
                    sessions=self.sessions,
                    server_name=server_name,
                )

                dynamic_tool = Tool(
                    tool_func,
                    name=f"{server_name}-{tool.name}",
                    description=tool.description,
                    max_retries=3,
                )
                dynamic_tool._parameters_json_schema = tool.inputSchema
                self.dynamic_tools.append(dynamic_tool)
                print(f"\nAdded dynamic tool: {dynamic_tool.name}")
                print(f"Description: {dynamic_tool.description}")
                print(f"Function: {dynamic_tool.function}")
                print(f"Prepare function: {dynamic_tool.prepare}")

            self.super_agent: Agent = Agent(
                model=OpenAIModel(
                    "gpt-4o-mini",
                    provider=OpenAIProvider(
                        api_key=settings.groq_api_key,
                    ),
                ),
                tools=self.dynamic_tools,
                retries=3,
            )

            @self.super_agent.system_prompt
            def super_agent_system_prompt():
                print("Super agent system prompt called")
                print("Server names", self.server_names)
                return (
                    f"You are an AI assistant that helps interact with the {', '.join(self.server_names)} servers. "
                    "You will use the available tools to process requests and provide responses."
                )

            # print(self.super_agent._function_tools)
            print(
                f"\nConnected to server {server_name} with tools:",
                [tool["name"] for tool in server_tools],
            )

    async def process_query(self, query: str, message_history: list[Message]) -> str:
        """Process a query using Claude and available tools"""

        print("-" * 100)

        # No time to actually implement this properly...
        conv_history = []
        for message in message_history[-20:]:
            if message.type == "user":
                conv_history.append(
                    ModelRequest(parts=[UserPromptPart(content=message.text_content)])
                )
            else:
                conv_history.append(
                    ModelResponse(parts=[TextPart(content=message.text_content)])
                )

        result = self.super_agent.run_sync(query, message_history=conv_history)
        for message in result.all_messages():
            print(f"AGENT RESPONSE MESSAGES: {message}")
        print("=" * 100)

        return result.data

    async def chat_loop(self):
        """Run an interactive chat loop"""
        print("MCP Client Started!")
        print("Type your queries or 'quit' to exit.")

        prev_messages = []

        while True:
            try:
                query = input("\nQuery: ").strip()

                if query.lower() in ["quit", "exit", "bye", "goodbye"]:
                    print("\nGoodbye!")
                    break

                response = await self.process_query(query, prev_messages)
                print(f"\n{response}")

                prev_messages.append(
                    Message(
                        type="user",
                        text_content=query,
                        message_id=str(uuid.uuid4()),
                        created_at=datetime.datetime.now(tz=datetime.timezone.utc),
                    )
                )

                prev_messages.append(
                    Message(
                        type="assistant",
                        text_content=response,
                        message_id=str(uuid.uuid4()),
                        created_at=datetime.datetime.now(tz=datetime.timezone.utc),
                    )
                )

            except Exception as e:
                import traceback

                traceback.print_exc()
                print(f"\nError: {str(e)}")

    async def server_loop(self):
        """Run an interactive chat loop"""
        repo = StateRepository()
        while True:
            # 1) Read the state
            state = await repo.read_state()

            # 2) If there are no tasks, sleep for a bit
            if not state.task_backlog:
                print("No tasks, sleeping for 0.5 seconds")
                await asyncio.sleep(0.5)
                continue

            # 3) There is at least one task, get the first one & write the state
            task = state.task_backlog.pop(0)
            state.current_task = task
            await repo.write_state(state)

            # 4) Process the task, find the conversation and add the message
            conversation = state.get_conversation(task.conversation_id)
            if conversation is None:
                print(
                    f"Conversation {task.conversation_id} not found when trying to process task"
                )
                continue

            # 5) Process the task, find the conversation and add the message
            agent_response_string = await self.process_query(
                conversation.messages[-1].text_content,
                conversation.messages[:-1],
            )

            # 6) Add the response to the conversation
            state = await repo.read_state()
            conversation = state.get_conversation(task.conversation_id)
            if conversation is None:
                print(
                    f"Conversation {task.conversation_id} not found when appending message"
                )
                continue

            conversation.composer_display_value = agent_response_string

            await repo.write_state(state)

            await asyncio.sleep(1.5)

            state = await repo.read_state()
            conversation = state.get_conversation(task.conversation_id)
            if not conversation:
                print(
                    f"Conversation {task.conversation_id} not found when appending message"
                )
                continue

            conversation.composer_display_value = ""
            conversation.messages.append(
                Message(
                    type="assistant",
                    text_content=agent_response_string,
                    message_id=str(uuid.uuid4()),
                    created_at=datetime.datetime.now(tz=datetime.timezone.utc),
                )
            )
            state.current_task = None
            await repo.write_state(state)

            send_twilio_message(
                messages=agent_response_string,
                to_=conversation.conversation_id,
            )

    async def cleanup(self):
        """Clean up resources"""
        await self.exit_stack.aclose()


async def main():
    while True:
        client = None
        try:
            client = MCPClient()
            await client.connect_to_server()
            await client.server_loop()
        except Exception as e:
            print(f"Error: {e}")
            import traceback

            traceback.print_exc()
        finally:
            if client:
                await client.cleanup()


if __name__ == "__main__":
    nest_asyncio.apply()
    asyncio.run(main())
