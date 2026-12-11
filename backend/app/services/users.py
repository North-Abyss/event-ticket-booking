"""User-account business rules and persistence.

Routers should only translate HTTP in/out. Keeping registration and credential
checks here makes the auth HTTP layer thin and lets the same rules be reused by
future CLI or admin-provisioning entrypoints.
"""

from __future__ import annotations

import sqlite3

from ..database import connect, transaction
from ..schemas import LoginRequest, RegisterRequest, UserOut
from ..security import hash_password, verify_password
from ..utils import utc_now_iso

USER_COLUMNS = "id, email, password_hash, full_name, role, created_at"


class UserServiceError(Exception):
    """Base class for user-account business-rule failures."""


class DuplicateEmailError(UserServiceError):
    pass


class InvalidCredentialsError(UserServiceError):
    pass


def _row_to_user(row: sqlite3.Row) -> UserOut:
    """Map a database row to the public user shape, dropping the password hash."""
    return UserOut(
        id=row["id"],
        email=row["email"],
        full_name=row["full_name"],
        role=row["role"],
        created_at=row["created_at"],
    )


def _fetch_by_email(database_path, email: str) -> sqlite3.Row | None:
    connection = connect(database_path)
    try:
        return connection.execute(
            f"SELECT {USER_COLUMNS} FROM users WHERE email = ? COLLATE NOCASE",
            (email,),
        ).fetchone()
    finally:
        connection.close()


def create_user(database_path, payload: RegisterRequest) -> UserOut:
    """Create a regular account; public registration can never self-assign admin."""
    created_at = utc_now_iso()

    try:
        with transaction(database_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO users (email, password_hash, full_name, role, created_at)
                VALUES (?, ?, ?, 'user', ?)
                """,
                (
                    payload.email,
                    hash_password(payload.password),
                    payload.full_name,
                    created_at,
                ),
            )
            user_id = int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        raise DuplicateEmailError("An account with this email already exists") from exc

    return UserOut(
        id=user_id,
        email=payload.email,
        full_name=payload.full_name,
        role="user",
        created_at=created_at,
    )


def authenticate_user(database_path, payload: LoginRequest) -> UserOut:
    """Verify credentials and return the matching profile.

    The same error is raised for an unknown email and a bad password so callers
    cannot use the response to enumerate registered accounts.
    """
    row = _fetch_by_email(database_path, payload.email)
    if row is None or not verify_password(payload.password, row["password_hash"]):
        raise InvalidCredentialsError("Invalid email or password")
    return _row_to_user(row)
