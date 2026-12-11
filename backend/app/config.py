"""Environment-backed application settings.

Settings are read once and passed into the app factory so tests can inject an isolated
file-backed database without touching the developer's local data.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    return Path(value).expanduser() if value else default


def _env_origins(name: str, default: str) -> tuple[str, ...]:
    raw = os.getenv(name, default)
    return tuple(origin.strip() for origin in raw.split(",") if origin.strip())


@dataclass(frozen=True, slots=True)
class Settings:
    database_path: Path = field(
        default_factory=lambda: _env_path("DATABASE_PATH", BASE_DIR / "data" / "app.db")
    )
    jwt_secret: str = field(
        default_factory=lambda: os.getenv("JWT_SECRET", "eventide-local-dev-secret-change-me")
    )
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = field(
        default_factory=lambda: int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
    )
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: _env_origins(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        )
    )
    admin_email: str = field(
        default_factory=lambda: os.getenv("ADMIN_EMAIL", "admin@eventide.dev")
    )
    admin_password: str = field(
        default_factory=lambda: os.getenv("ADMIN_PASSWORD", "AdminPass123!")
    )
    admin_name: str = field(
        default_factory=lambda: os.getenv("ADMIN_NAME", "Eventide Admin")
    )
