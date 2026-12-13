import os
from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import auth, bookings, catalog
from .store import initialize


def create_app(
    database: Path | str | None = None,
    *,
    clock: Callable[[], datetime] | None = None,
    frontend: Path | str | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialize(app.state.database)
        yield

    app = FastAPI(title="Eventline API", version="1.0.0", lifespan=lifespan)
    app.state.database = Path(database or os.getenv("EVENTLINE_DB", "data/eventline.sqlite3"))
    app.state.clock = clock or (lambda: datetime.now(UTC))
    app.include_router(auth.router)
    app.include_router(catalog.router)
    app.include_router(bookings.router)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    dist = frontend or os.getenv("EVENTLINE_FRONTEND")
    if dist:
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    return app


app = create_app()
