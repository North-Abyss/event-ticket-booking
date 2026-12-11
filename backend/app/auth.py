"""FastAPI authentication dependencies.

JWT/password primitives live in ``app.security``. This module only turns a
Bearer credential into the current database-backed user and enforces roles.
"""

from __future__ import annotations

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import Settings
from .database import connect
from .schemas import UserOut
from .security import (  # Re-exported for existing callers and tests.
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> UserOut:
    """Resolve the authenticated user from a verified Bearer token and the database.

    The database lookup is deliberate: role changes take effect immediately
    instead of lingering until an old JWT expires.
    """
    if credentials is None:
        raise _unauthorized()

    settings: Settings = request.app.state.settings
    try:
        payload = decode_access_token(credentials.credentials, settings)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        raise _unauthorized() from None

    connection = connect(request.app.state.db_path)
    try:
        row = connection.execute(
            "SELECT id, email, full_name, role, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    finally:
        connection.close()

    if row is None:
        raise _unauthorized()

    return UserOut.model_validate(dict(row))


def require_admin(current_user: UserOut = Depends(get_current_user)) -> UserOut:
    """Allow only users whose current database role is admin."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user
