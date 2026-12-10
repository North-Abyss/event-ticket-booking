from __future__ import annotations

import sqlite3
from dataclasses import replace

from fastapi.testclient import TestClient

from app.auth import verify_password
from app.config import Settings
from app.main import create_app


def test_startup_seeds_the_default_admin(client, settings: Settings) -> None:
    connection = sqlite3.connect(settings.database_path)
    connection.row_factory = sqlite3.Row
    try:
        user = connection.execute(
            "SELECT email, password_hash, full_name, role FROM users WHERE email = ?",
            (settings.admin_email,),
        ).fetchone()
    finally:
        connection.close()

    assert user is not None
    assert user["email"] == settings.admin_email
    assert user["full_name"] == settings.admin_name
    assert user["role"] == "admin"
    assert user["password_hash"] != settings.admin_password
    assert verify_password(settings.admin_password, user["password_hash"])


def test_startup_seed_uses_configured_admin_credentials(settings: Settings) -> None:
    custom = replace(
        settings,
        admin_email="reviewer@example.com",
        admin_password="ReviewerPass123!",
        admin_name="Reviewer Account",
    )

    with TestClient(create_app(settings=custom)) as client:
        assert client.get("/api/health").status_code == 200

    connection = sqlite3.connect(settings.database_path)
    connection.row_factory = sqlite3.Row
    try:
        user = connection.execute(
            "SELECT email, password_hash, full_name, role FROM users WHERE email = ?",
            ("reviewer@example.com",),
        ).fetchone()
    finally:
        connection.close()

    assert user is not None
    assert user["full_name"] == "Reviewer Account"
    assert user["role"] == "admin"
    assert verify_password("ReviewerPass123!", user["password_hash"])


def test_existing_seeded_email_is_promoted_without_password_reset(settings: Settings) -> None:
    with TestClient(create_app(settings=settings)) as client:
        assert client.get("/api/health").status_code == 200

    connection = sqlite3.connect(settings.database_path)
    try:
        connection.execute(
            "UPDATE users SET role = 'user', password_hash = ? WHERE email = ?",
            ("custom-hash", settings.admin_email),
        )
        connection.commit()
    finally:
        connection.close()

    with TestClient(create_app(settings=settings)) as client:
        assert client.get("/api/health").status_code == 200

    connection = sqlite3.connect(settings.database_path)
    connection.row_factory = sqlite3.Row
    try:
        user = connection.execute(
            "SELECT password_hash, role FROM users WHERE email = ?",
            (settings.admin_email,),
        ).fetchone()
    finally:
        connection.close()

    assert user is not None
    assert user["role"] == "admin"
    assert user["password_hash"] == "custom-hash"
