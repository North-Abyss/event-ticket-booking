"""Idempotent default-admin seeding.

Runs automatically on application startup and can also be invoked manually with
``python -m app.seed``. Existing accounts are promoted but never given a new password.
"""

from __future__ import annotations

from datetime import datetime, timezone

from .auth import hash_password
from .config import Settings
from .database import init_db, transaction


def seed_default_admin(settings: Settings) -> None:
    email = settings.admin_email.strip().lower()
    full_name = settings.admin_name.strip()
    if not email or not settings.admin_password:
        return

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with transaction(settings.database_path) as connection:
        existing = connection.execute(
            "SELECT id, role FROM users WHERE email = ? COLLATE NOCASE",
            (email,),
        ).fetchone()

        if existing is None:
            connection.execute(
                """
                INSERT INTO users (email, password_hash, full_name, role, created_at)
                VALUES (?, ?, ?, 'admin', ?)
                """,
                (email, hash_password(settings.admin_password), full_name, now),
            )
            return

        if existing["role"] != "admin":
            connection.execute(
                "UPDATE users SET role = 'admin' WHERE id = ?",
                (existing["id"],),
            )


def main() -> None:
    settings = Settings()
    init_db(settings.database_path)
    seed_default_admin(settings)
    print(f"Database ready at {settings.database_path}")
    print(f"Admin account ready: {settings.admin_email}")


if __name__ == "__main__":
    main()
