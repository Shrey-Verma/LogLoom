import asyncio
from functools import lru_cache

from models import State
from motor.core import AgnosticClient
from motor.motor_asyncio import AsyncIOMotorClient
from settings import settings


@lru_cache
def init_async_mongo_client() -> AgnosticClient:
    async_mongo_client = AsyncIOMotorClient(settings.mongodb_uri)
    async_mongo_client.get_io_loop = asyncio.get_event_loop
    return async_mongo_client


async_mongo_client = init_async_mongo_client()


class StateRepository:
    def __init__(self):
        self.state_collection = async_mongo_client["demo"]["state"]

    async def write_state(self, state: State) -> None:
        await self.state_collection.update_one(
            {"_id": "state"},
            {"$set": state.model_dump(mode="json", by_alias=True)},
            upsert=True,
        )

    async def read_state(self) -> State:
        state_doc = await self.state_collection.find_one({"_id": "state"})
        if state_doc is None:
            return State(conversations=[], task_backlog=[], current_task=None)
        return State.model_validate(state_doc)

    async def remove_everything(self) -> None:
        await self.state_collection.delete_many({})
