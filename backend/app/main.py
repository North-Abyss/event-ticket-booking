"""FastAPI application factory and entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import Settings
from .database import check_connection, init_db
from .routers.auth import router as auth_router
from .routers.bookings import router as bookings_router
from .routers.events import router as events_router
from .seed import seed_default_admin

logger = logging.getLogger("eventide")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings: Settings = app.state.settings
    database_path = app.state.db_path

    init_db(database_path)
    seed_default_admin(settings)

    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build an app with injectable settings so tests use an isolated file database."""
    resolved_settings = settings or Settings()

    app = FastAPI(
        title="Eventide API",
        description="Event ticket booking API for the Incubyte TDD Kata.",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = resolved_settings
    app.state.db_path = resolved_settings.database_path

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved_settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health", tags=["health"])
    @app.get("/health", include_in_schema=False)
    def health(request: Request):
        """Verify the service and its real file-backed SQLite database are reachable."""
        try:
            check_connection(request.app.state.db_path)
        except Exception:
            logger.warning("Health check failed: database unavailable", exc_info=True)
            return JSONResponse(
                status_code=503,
                content={"status": "error", "database": "unavailable"},
            )
        return {"status": "ok", "database": "connected"}

    app.include_router(auth_router)
    app.include_router(events_router)
    app.include_router(bookings_router)

    return app


app = create_app()
