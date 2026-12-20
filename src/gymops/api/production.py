from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from gymops.api.main import app as api_app
from gymops.services.demo import (
    demo_mode_enabled,
    initialize_demo_database,
)

DEFAULT_FRONTEND_DIR = (
    Path(__file__).resolve().parents[3]
    / "frontend"
    / "dist"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if demo_mode_enabled():
        initialize_demo_database()

    yield


def create_app(frontend_dir: Path | None = None) -> FastAPI:
    app = FastAPI(
        title="GymOperations",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    app.mount("/api", api_app)

    app.mount(
        "/",
        StaticFiles(
            directory=frontend_dir or DEFAULT_FRONTEND_DIR,
            html=True,
        ),
        name="frontend",
    )

    return app