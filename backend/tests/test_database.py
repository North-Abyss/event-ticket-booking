from __future__ import annotations

import sqlite3

import pytest

from app.database import connect, transaction


def test_connection_enables_foreign_keys_and_wal(settings, client) -> None:
    connection = connect(settings.database_path)
    try:
        foreign_keys = connection.execute("PRAGMA foreign_keys").fetchone()[0]
        journal_mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
        busy_timeout = connection.execute("PRAGMA busy_timeout").fetchone()[0]
    finally:
        connection.close()

    assert foreign_keys == 1
    assert journal_mode.lower() == "wal"
    assert busy_timeout == 5000


def test_foreign_key_constraint_is_enforced(settings, client) -> None:
    connection = connect(settings.database_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO bookings (
                    user_id, event_id, tickets, unit_price_cents,
                    total_price_cents, status, booked_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (999, 999, 1, 1000, 1000, "confirmed", "2026-12-10T00:00:00Z"),
            )
    finally:
        connection.close()


def test_transaction_commits_on_success(settings, client) -> None:
    with transaction(settings.database_path) as connection:
        connection.execute(
            """
            INSERT INTO users (email, password_hash, full_name, role, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            ("commit@example.com", "hash", "Commit User", "user", "2026-12-10T00:00:00Z"),
        )

    connection = connect(settings.database_path)
    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM users WHERE email = ?", ("commit@example.com",)
        ).fetchone()[0]
    finally:
        connection.close()

    assert count == 1


def test_transaction_rolls_back_on_error(settings, client) -> None:
    with pytest.raises(RuntimeError, match="force rollback"):
        with transaction(settings.database_path) as connection:
            connection.execute(
                """
                INSERT INTO users (email, password_hash, full_name, role, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                ("rollback@example.com", "hash", "Rollback User", "user", "2026-12-10T00:00:00Z"),
            )
            raise RuntimeError("force rollback")

    connection = connect(settings.database_path)
    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM users WHERE email = ?", ("rollback@example.com",)
        ).fetchone()[0]
    finally:
        connection.close()

    assert count == 0
