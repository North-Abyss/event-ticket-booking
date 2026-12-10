"""File-backed SQLite connection and transaction helpers.

Every write that mutates seat inventory will use ``transaction()``, which acquires the
write lock with ``BEGIN IMMEDIATE`` up front. This prevents check-then-write races
between concurrent booking requests.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .models import SCHEMA_SQL, resolve_database_path

SQLITE_BUSY_TIMEOUT_MS = 5000


def connect(database_path: str | Path) -> sqlite3.Connection:
    """Open a configured SQLite connection to a real file, creating its directory."""
    path = resolve_database_path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        str(path),
        timeout=SQLITE_BUSY_TIMEOUT_MS / 1000,
        isolation_level=None,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = NORMAL")
    connection.execute(f"PRAGMA busy_timeout = {SQLITE_BUSY_TIMEOUT_MS}")
    return connection


def init_db(database_path: str | Path) -> None:
    """Create tables/indexes if they do not exist. Safe to run repeatedly."""
    connection = connect(database_path)
    try:
        connection.executescript(SCHEMA_SQL)
    finally:
        connection.close()


def check_connection(database_path: str | Path) -> None:
    """Raise if the database file cannot be opened or queried."""
    connection = connect(database_path)
    try:
        connection.execute("SELECT 1").fetchone()
    finally:
        connection.close()


@contextmanager
def transaction(database_path: str | Path) -> Iterator[sqlite3.Connection]:
    """Run a write transaction atomically.

    Commits on success, rolls back on any exception, and always closes the connection.
    """
    connection = connect(database_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()
