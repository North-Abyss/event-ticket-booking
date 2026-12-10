"""SQLite schema definitions and initialization.

The database is always a real file on disk. Tests inject a temporary path via Settings,
so no test relies on an in-memory database.
"""

from __future__ import annotations

from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    full_name     TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user'
                  CHECK (role IN ('user', 'admin')),
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    event_code       TEXT NOT NULL COLLATE NOCASE UNIQUE,
    name             TEXT NOT NULL,
    venue            TEXT NOT NULL,
    category         TEXT NOT NULL,
    starts_at        TEXT NOT NULL,
    price_cents      INTEGER NOT NULL CHECK (price_cents >= 0),
    seats_available  INTEGER NOT NULL CHECK (seats_available >= 0),
    created_at       TEXT NOT NULL,
    updated_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bookings (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    event_id          INTEGER NOT NULL REFERENCES events(id) ON DELETE RESTRICT,
    tickets           INTEGER NOT NULL CHECK (tickets >= 1),
    unit_price_cents  INTEGER NOT NULL CHECK (unit_price_cents >= 0),
    total_price_cents INTEGER NOT NULL CHECK (total_price_cents >= 0),
    status            TEXT NOT NULL DEFAULT 'confirmed'
                      CHECK (status IN ('confirmed', 'cancelled')),
    booked_at         TEXT NOT NULL,
    cancelled_at      TEXT,
    CHECK (total_price_cents = unit_price_cents * tickets)
);

CREATE INDEX IF NOT EXISTS idx_events_starts_at ON events(starts_at);
CREATE INDEX IF NOT EXISTS idx_events_category ON events(category);
CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings(user_id);
CREATE INDEX IF NOT EXISTS idx_bookings_event ON bookings(event_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_nocase ON users(email COLLATE NOCASE);
CREATE UNIQUE INDEX IF NOT EXISTS uq_events_code_nocase ON events(event_code COLLATE NOCASE);
"""


def resolve_database_path(database_path: str | Path) -> Path:
    return Path(database_path).expanduser()
