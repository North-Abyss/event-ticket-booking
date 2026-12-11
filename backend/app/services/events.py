"""Event CRUD business rules and persistence."""

from __future__ import annotations

import sqlite3

from ..database import connect, transaction
from ..money import from_cents, to_cents
from ..schemas import EventCreate, EventOut, EventUpdate
from ..utils import to_iso_utc, utc_now_iso

EVENT_SELECT_SQL = (
    "SELECT id, event_code, name, venue, category, starts_at, price_cents, "
    "seats_available, created_at, updated_at FROM events"
)
EVENT_BY_ID_SQL = EVENT_SELECT_SQL + " WHERE id = ?"


class EventServiceError(Exception):
    """Base class for event business-rule failures."""


class EventNotFoundError(EventServiceError):
    pass


class DuplicateEventCodeError(EventServiceError):
    pass


class EventHasBookingsError(EventServiceError):
    pass


def row_to_event(row: sqlite3.Row) -> EventOut:
    return EventOut(
        id=row["id"],
        event_code=row["event_code"],
        name=row["name"],
        venue=row["venue"],
        category=row["category"],
        starts_at=row["starts_at"],
        price=from_cents(row["price_cents"]),
        seats_available=row["seats_available"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def get_event(database_path, event_id: int) -> EventOut | None:
    connection = connect(database_path)
    try:
        row = connection.execute(
            EVENT_BY_ID_SQL, (event_id,)
        ).fetchone()
    finally:
        connection.close()
    return row_to_event(row) if row is not None else None


def list_events(database_path, *, include_past: bool = False) -> list[EventOut]:
    sql = EVENT_SELECT_SQL
    values: tuple = ()
    if not include_past:
        sql += " WHERE starts_at > ?"
        values = (utc_now_iso(),)
    sql += " ORDER BY starts_at ASC, id ASC"

    connection = connect(database_path)
    try:
        rows = connection.execute(sql, values).fetchall()
    finally:
        connection.close()
    return [row_to_event(row) for row in rows]


def _duplicate_code_error() -> DuplicateEventCodeError:
    return DuplicateEventCodeError("An event with this event code already exists")


def create_event(database_path, payload: EventCreate) -> EventOut:
    now = utc_now_iso()
    created = EventOut(
        id=0,
        event_code=payload.event_code,
        name=payload.name,
        venue=payload.venue,
        category=payload.category,
        starts_at=to_iso_utc(payload.starts_at),
        price=from_cents(to_cents(payload.price)),
        seats_available=payload.seats_available,
        created_at=now,
        updated_at=now,
    )

    try:
        with transaction(database_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO events (
                    event_code, name, venue, category, starts_at,
                    price_cents, seats_available, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    created.event_code,
                    created.name,
                    created.venue,
                    created.category,
                    created.starts_at,
                    to_cents(payload.price),
                    created.seats_available,
                    created.created_at,
                    created.updated_at,
                ),
            )
            created.id = int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        if "event_code" in str(exc):
            raise _duplicate_code_error() from exc
        raise

    return created


def update_event(database_path, event_id: int, payload: EventUpdate) -> EventOut:
    now = utc_now_iso()

    try:
        with transaction(database_path) as connection:
            existing = connection.execute(
                "SELECT id FROM events WHERE id = ?", (event_id,)
            ).fetchone()
            if existing is None:
                raise EventNotFoundError("Event not found")

            connection.execute(
                """
                UPDATE events SET
                    event_code = COALESCE(?, event_code),
                    name = COALESCE(?, name),
                    venue = COALESCE(?, venue),
                    category = COALESCE(?, category),
                    starts_at = COALESCE(?, starts_at),
                    price_cents = COALESCE(?, price_cents),
                    seats_available = COALESCE(?, seats_available),
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    payload.event_code,
                    payload.name,
                    payload.venue,
                    payload.category,
                    to_iso_utc(payload.starts_at) if payload.starts_at else None,
                    to_cents(payload.price) if payload.price is not None else None,
                    payload.seats_available,
                    now,
                    event_id,
                ),
            )
            row = connection.execute(
                EVENT_BY_ID_SQL, (event_id,)
            ).fetchone()
    except sqlite3.IntegrityError as exc:
        if "event_code" in str(exc):
            raise _duplicate_code_error() from exc
        raise

    return row_to_event(row)


def delete_event(database_path, event_id: int) -> None:
    with transaction(database_path) as connection:
        existing = connection.execute(
            "SELECT id FROM events WHERE id = ?", (event_id,)
        ).fetchone()
        if existing is None:
            raise EventNotFoundError("Event not found")

        booking_count = connection.execute(
            "SELECT COUNT(*) FROM bookings WHERE event_id = ?", (event_id,)
        ).fetchone()[0]
        if booking_count:
            raise EventHasBookingsError("Event has bookings and cannot be deleted")

        connection.execute("DELETE FROM events WHERE id = ?", (event_id,))
