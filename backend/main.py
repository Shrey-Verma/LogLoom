import asyncio
from functools import lru_cache

import uvicorn
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from motor.core import AgnosticClient
from motor.motor_asyncio import AsyncIOMotorClient
from service import StateRepository
from settings import settings
from whatsapp import router as whatsapp_router

app: FastAPI = FastAPI()

# Add CORS middleware to allow requests from localhost:3000
app.add_middleware(
    CORSMiddleware,
    # TODO: allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(whatsapp_router)


@lru_cache
def init_async_mongo_client() -> AgnosticClient:
    async_mongo_client = AsyncIOMotorClient(settings.mongodb_uri)
    async_mongo_client.get_io_loop = asyncio.get_event_loop
    return async_mongo_client


@app.websocket("/state")
async def state_websocket(websocket: WebSocket):
    repo = StateRepository()
    try:
        await websocket.accept()
        while True:
            state = await repo.read_state()
            await websocket.send_json(state.model_dump(mode="json", by_alias=True))
            await asyncio.sleep(0.1)
    except Exception as e:
        # Handle any other unexpected errors
        print(f"WebSocket error: {str(e)}")


@app.post("/chaos")
async def run_chaos():
    """Endpoint to trigger chaos mode - generates random conversations and messages"""
    try:
        from chaos import main as chaos_main

        asyncio.create_task(chaos_main())
        return {"status": "success", "message": "Chaos mode initiated"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    repo = StateRepository()
    asyncio.run(repo.remove_everything())

    uvicorn.run(app, host="0.0.0.0", port=9999)
