"""Authentication endpoints: registration, login, and current-user lookup."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request, status

from ..auth import create_access_token, get_current_user, hash_password, verify_password
from ..config import Settings
from ..database import connect, transaction
from ..schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut
from ..utils import utc_now_iso

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _invalid_credentials() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _fetch_user_by_email(database_path, email: str) -> sqlite3.Row | None:
    connection = connect(database_path)
    try:
        return connection.execute(
            "SELECT id, email, password_hash, full_name, role, created_at "
            "FROM users WHERE email = ? COLLATE NOCASE",
            (email,),
        ).fetchone()
    finally:
        connection.close()


def _token_response(user: UserOut, settings: Settings) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, user.role, settings),
        user=user,
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: RegisterRequest, request: Request) -> TokenResponse:
    """Create a regular user account and return a token for immediate login."""
    settings: Settings = request.app.state.settings
    database_path = request.app.state.db_path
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
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from exc

    user = UserOut(
        id=int(user_id),
        email=payload.email,
        full_name=payload.full_name,
        role="user",
        created_at=created_at,
    )
    return _token_response(user, settings)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request) -> TokenResponse:
    """Authenticate with email/password and return a JWT."""
    settings: Settings = request.app.state.settings
    row = _fetch_user_by_email(request.app.state.db_path, payload.email)

    if row is None or not verify_password(payload.password, row["password_hash"]):
        raise _invalid_credentials()

    user = UserOut(
        id=row["id"],
        email=row["email"],
        full_name=row["full_name"],
        role=row["role"],
        created_at=row["created_at"],
    )
    return _token_response(user, settings)


@router.get("/me", response_model=UserOut)
def me(current_user: UserOut = Depends(get_current_user)) -> UserOut:
    """Return the authenticated user's current database-backed profile."""
    return current_user
