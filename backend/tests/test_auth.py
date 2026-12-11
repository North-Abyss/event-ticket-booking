from __future__ import annotations

import sqlite3
from dataclasses import replace
from datetime import timedelta

import jwt
import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from app.auth import create_access_token, require_admin, verify_password
from app.config import Settings
from app.database import transaction
from app.main import create_app

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
ME_URL = "/api/auth/me"


def register_user(
    client: TestClient,
    *,
    email: str = "ada@example.com",
    password: str = "S3curePass!",
    full_name: str = "Ada Lovelace",
) -> dict:
    response = client.post(
        REGISTER_URL,
        json={"email": email, "password": password, "full_name": full_name},
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def fetch_user(database_path, email: str) -> sqlite3.Row | None:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        return connection.execute(
            "SELECT id, email, password_hash, full_name, role, created_at "
            "FROM users WHERE email = ? COLLATE NOCASE",
            (email,),
        ).fetchone()
    finally:
        connection.close()


def test_register_creates_a_user_and_returns_a_token(client, settings: Settings) -> None:
    response = client.post(
        REGISTER_URL,
        json={
            "email": "  Ada@Example.COM ",
            "password": "S3curePass!",
            "full_name": "  Ada Lovelace  ",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "ada@example.com"
    assert body["user"]["full_name"] == "Ada Lovelace"
    assert body["user"]["role"] == "user"
    assert body["user"]["created_at"]
    assert "password_hash" not in body["user"]

    stored = fetch_user(settings.database_path, "ada@example.com")
    assert stored is not None
    assert stored["password_hash"] != "S3curePass!"
    assert verify_password("S3curePass!", stored["password_hash"])


def test_register_rejects_duplicate_email_case_insensitively(client) -> None:
    register_user(client, email="ada@example.com")

    response = client.post(
        REGISTER_URL,
        json={
            "email": "ADA@EXAMPLE.COM",
            "password": "AnotherPass!",
            "full_name": "Ada Again",
        },
    )

    assert response.status_code == 409
    assert "already" in response.json()["detail"].lower()


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "password": "S3curePass!", "full_name": "Ada"},
        {"email": "ada@example.com", "password": "short", "full_name": "Ada"},
        {"email": "ada@example.com", "password": "x" * 129, "full_name": "Ada"},
        {"email": "ada@example.com", "password": "S3curePass!", "full_name": "   "},
        {"email": "ada@example.com", "password": "S3curePass!"},
        {"email": "ada@example.com", "full_name": "Ada"},
        {
            "email": "ada@example.com",
            "password": "S3curePass!",
            "full_name": "Ada",
            "role": "admin",
        },
    ],
)
def test_register_rejects_invalid_payloads(client, payload: dict) -> None:
    response = client.post(REGISTER_URL, json=payload)

    assert response.status_code == 422


def test_register_cannot_self_assign_admin(client, settings: Settings) -> None:
    response = client.post(
        REGISTER_URL,
        json={
            "email": "sneaky@example.com",
            "password": "S3curePass!",
            "full_name": "Sneaky User",
            "role": "admin",
        },
    )

    assert response.status_code == 422
    assert fetch_user(settings.database_path, "sneaky@example.com") is None


def test_login_returns_a_token_and_is_case_insensitive_for_email(client) -> None:
    register_user(client, email="ada@example.com")

    response = client.post(
        LOGIN_URL,
        json={"email": "ADA@EXAMPLE.COM", "password": "S3curePass!"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "ada@example.com"
    assert body["user"]["role"] == "user"


def test_login_rejects_wrong_password_and_unknown_email_with_the_same_error(client) -> None:
    register_user(client, email="ada@example.com")

    wrong_password = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "WrongPass123!"},
    )
    unknown_email = client.post(
        LOGIN_URL,
        json={"email": "nobody@example.com", "password": "S3curePass!"},
    )

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json()["detail"] == unknown_email.json()["detail"]
    assert wrong_password.json()["detail"] == "Invalid email or password"


def test_registration_token_contains_user_and_expiry_claims(client, settings: Settings) -> None:
    body = register_user(client, email="ada@example.com")

    claims = jwt.decode(
        body["access_token"],
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
    )

    assert claims["sub"] == str(body["user"]["id"])
    assert claims["role"] == "user"
    assert claims["exp"] > claims["iat"]


def test_me_returns_the_current_user(client) -> None:
    body = register_user(client)

    response = client.get(ME_URL, headers=auth_headers(body["access_token"]))

    assert response.status_code == 200
    assert response.json() == body["user"]


def test_me_requires_a_bearer_token(client) -> None:
    response = client.get(ME_URL)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("token", ["not-a-jwt", "a.b.c", ""])
def test_me_rejects_malformed_tokens(client, token: str) -> None:
    response = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_me_rejects_expired_tokens(client, settings: Settings) -> None:
    body = register_user(client)
    expired = create_access_token(
        user_id=body["user"]["id"],
        role="user",
        settings=settings,
        expires_delta=timedelta(minutes=-1),
    )

    response = client.get(ME_URL, headers=auth_headers(expired))

    assert response.status_code == 401


def test_me_rejects_tokens_signed_with_another_secret(client, settings: Settings) -> None:
    body = register_user(client)
    other_settings = replace(settings, jwt_secret="a-different-secret-that-is-long-enough")
    forged = create_access_token(
        user_id=body["user"]["id"],
        role="user",
        settings=other_settings,
    )

    response = client.get(ME_URL, headers=auth_headers(forged))

    assert response.status_code == 401


def test_deleted_user_tokens_are_rejected(client, settings: Settings) -> None:
    body = register_user(client)
    with transaction(settings.database_path) as connection:
        connection.execute("DELETE FROM users WHERE id = ?", (body["user"]["id"],))

    response = client.get(ME_URL, headers=auth_headers(body["access_token"]))

    assert response.status_code == 401


def test_admin_guard_rejects_regular_users_and_allows_admins(client, settings: Settings) -> None:
    probe_app = create_app(settings=settings)

    @probe_app.get("/api/test/admin-probe")
    def admin_probe(user=Depends(require_admin)):
        return {"email": user.email, "role": user.role}

    with TestClient(probe_app) as probe_client:
        regular = register_user(probe_client, email="regular@example.com")
        admin_login = probe_client.post(
            LOGIN_URL,
            json={
                "email": settings.admin_email,
                "password": settings.admin_password,
            },
        )
        assert admin_login.status_code == 200

        missing = probe_client.get("/api/test/admin-probe")
        forbidden = probe_client.get(
            "/api/test/admin-probe",
            headers=auth_headers(regular["access_token"]),
        )
        allowed = probe_client.get(
            "/api/test/admin-probe",
            headers=auth_headers(admin_login.json()["access_token"]),
        )

    assert missing.status_code == 401
    assert forbidden.status_code == 403
    assert allowed.status_code == 200
    assert allowed.json() == {"email": settings.admin_email, "role": "admin"}


def test_role_changes_are_reflected_for_existing_tokens(client, settings: Settings) -> None:
    probe_app = create_app(settings=settings)

    @probe_app.get("/api/test/admin-probe")
    def admin_probe(user=Depends(require_admin)):
        return {"email": user.email, "role": user.role}

    with TestClient(probe_app) as probe_client:
        regular = register_user(probe_client, email="promoted@example.com")
        headers = auth_headers(regular["access_token"])

        before = probe_client.get("/api/test/admin-probe", headers=headers)

        with transaction(settings.database_path) as connection:
            connection.execute(
                "UPDATE users SET role = 'admin' WHERE id = ?",
                (regular["user"]["id"],),
            )

        after = probe_client.get("/api/test/admin-probe", headers=headers)

    assert before.status_code == 403
    assert after.status_code == 200
    assert after.json()["role"] == "admin"
