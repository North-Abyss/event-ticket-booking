"""Authentication HTTP routes; account rules live in services.users."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from ..auth import get_current_user
from ..config import Settings
from ..schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut
from ..security import create_access_token
from ..services import users as user_service
from ..services.users import DuplicateEmailError, InvalidCredentialsError

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _invalid_credentials() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password",
        headers={"WWW-Authenticate": "Bearer"},
    )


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
    try:
        user = user_service.create_user(request.app.state.db_path, payload)
    except DuplicateEmailError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return _token_response(user, request.app.state.settings)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request) -> TokenResponse:
    """Authenticate with email/password and return a JWT."""
    try:
        user = user_service.authenticate_user(request.app.state.db_path, payload)
    except InvalidCredentialsError as exc:
        raise _invalid_credentials() from exc
    return _token_response(user, request.app.state.settings)


@router.get("/me", response_model=UserOut)
def me(current_user: UserOut = Depends(get_current_user)) -> UserOut:
    """Return the authenticated user's current database-backed profile."""
    return current_user
