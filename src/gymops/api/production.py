from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from gymops.api.main import app as api_app

DEFAULT_FRONTEND_DIR = (
    Path(__file__).resolve().parents[3]
    / "frontend"
    / "dist"
)


def create_app(frontend_dir: Path | None = None) -> FastAPI:
    app = FastAPI(
        title="GymOperations",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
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