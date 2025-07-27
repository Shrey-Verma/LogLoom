from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.code_diffs import router as code_diffs_router
from api.events import lifespan
from api.github_app import router as github_app_router
from api.main_app import router as main_app_router
from app.connections.connection_router import router as connection_router
from app.projects.project_router import router as project_router
from app.users.user_router import router as user_router


def create_app() -> FastAPI:
    app = FastAPI(
        lifespan=lifespan,
        title="Universal Backend API",
        # TODO: version control openapi_url: openapi_url=f"{settings.API_V1_STR}/openapi.json"
        # TODO: version control root_path: root_path="/api/v1"
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        # TODO: allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Add routers
    app.include_router(connection_router)
    app.include_router(github_app_router)
    app.include_router(main_app_router)
    app.include_router(code_diffs_router)
    app.include_router(user_router)
    app.include_router(project_router)
    return app


app = create_app()
