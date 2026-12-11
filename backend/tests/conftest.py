from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from tests.helpers import future_iso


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


@pytest.fixture
def admin_headers(client, settings: Settings) -> dict[str, str]:
    response = client.post(
        "/api/auth/login",
        json={"email": settings.admin_email, "password": settings.admin_password},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def attendee(client) -> dict:
    response = client.post(
        "/api/auth/register",
        json={
            "email": "attendee@example.com",
            "password": "S3curePass!",
            "full_name": "Attendee User",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    return {
        "user": body["user"],
        "token": body["access_token"],
        "headers": {"Authorization": f"Bearer {body['access_token']}"},
    }


@pytest.fixture
def second_attendee(client) -> dict:
    response = client.post(
        "/api/auth/register",
        json={
            "email": "second@example.com",
            "password": "S3curePass!",
            "full_name": "Second Attendee",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    return {
        "user": body["user"],
        "token": body["access_token"],
        "headers": {"Authorization": f"Bearer {body['access_token']}"},
    }


@pytest.fixture
def user_headers(attendee) -> dict[str, str]:
    return attendee["headers"]


@pytest.fixture
def create_event(client, admin_headers):
    counter = {"value": 0}

    def _create(**overrides):
        counter["value"] += 1
        payload = {
            "event_code": f"EVT-{counter['value']:03d}",
            "name": f"Test Event {counter['value']}",
            "venue": "Test Venue",
            "category": "concert",
            "starts_at": future_iso(),
            "price": 50.0,
            "seats_available": 25,
        }
        payload.update(overrides)
        response = client.post("/api/events", headers=admin_headers, json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _create
