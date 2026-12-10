from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Real file-backed SQLite settings for a single test."""
    return Settings(database_path=tmp_path / "eventide-test.db")


@pytest.fixture
def app(settings: Settings):
    return create_app(settings=settings)


@pytest.fixture
def client(app):
    # Entering the context manager runs the FastAPI lifespan (schema + admin seed).
    with TestClient(app) as test_client:
        yield test_client
