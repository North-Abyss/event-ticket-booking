from __future__ import annotations

import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_health_returns_ok_and_uses_a_real_file_database(client, settings: Settings) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
    assert settings.database_path.is_file()
    assert settings.database_path.stat().st_size > 0


def test_health_alias_returns_ok(client) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_startup_creates_the_full_schema(client, settings: Settings) -> None:
    connection = sqlite3.connect(settings.database_path)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
    finally:
        connection.close()

    assert {"users", "events", "bookings"} <= tables


def test_health_returns_503_when_the_database_is_unavailable(
    app, settings: Settings, tmp_path: Path
) -> None:
    with TestClient(app) as test_client:
        broken_path = tmp_path / "not-a-database"
        broken_path.mkdir()
        app.state.db_path = broken_path

        response = test_client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unavailable"}


def test_startup_is_idempotent_for_schema_and_admin_seed(settings: Settings) -> None:
    with TestClient(create_app(settings=settings)) as client:
        assert client.get("/api/health").status_code == 200

    connection = sqlite3.connect(settings.database_path)
    try:
        first_hash = connection.execute(
            "SELECT password_hash FROM users WHERE email = ?",
            (settings.admin_email,),
        ).fetchone()[0]
    finally:
        connection.close()

    with TestClient(create_app(settings=settings)) as client:
        assert client.get("/api/health").status_code == 200

    connection = sqlite3.connect(settings.database_path)
    try:
        user_count = connection.execute(
            "SELECT COUNT(*) FROM users WHERE lower(email) = lower(?)",
            (settings.admin_email,),
        ).fetchone()[0]
        second_hash = connection.execute(
            "SELECT password_hash FROM users WHERE email = ?",
            (settings.admin_email,),
        ).fetchone()[0]
    finally:
        connection.close()

    assert user_count == 1
    assert second_hash == first_hash
