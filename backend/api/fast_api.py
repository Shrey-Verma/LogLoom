from api.events import lifespan
from api.main_app import router as main_app_router
from api.github_app import router as github_app_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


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
    app.include_router(main_app_router)
    app.include_router(github_app_router)
    return app


app = create_app()
