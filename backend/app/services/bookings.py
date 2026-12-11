"""Booking and seat-inventory business rules.

Every seat mutation runs inside a single ``BEGIN IMMEDIATE`` transaction so that
concurrent requests cannot oversell the last seat. The conditional UPDATE is a
defence-in-depth guard in addition to the pre-checks that produce precise errors.
"""

from __future__ import annotations

import sqlite3

from ..database import connect, transaction
from ..money import from_cents
from ..schemas import BookingOut, EventOut
from ..utils import utc_now_iso
from .events import EVENT_BY_ID_SQL, EventNotFoundError, row_to_event

BOOKING_COLUMNS = (
    "id, user_id, event_id, tickets, unit_price_cents, total_price_cents, "
    "status, booked_at, cancelled_at"
)
BOOKING_BY_ID_SQL = f"SELECT {BOOKING_COLUMNS} FROM bookings WHERE id = ?"


class BookingServiceError(Exception):
    """Base class for booking business-rule failures."""


class EventAlreadyStartedError(BookingServiceError):
    pass


class EventSoldOutError(BookingServiceError):
    pass


class InsufficientSeatsError(BookingServiceError):
    pass


def booking_to_out(connection: sqlite3.Connection, row: sqlite3.Row) -> BookingOut:
    """Serialize a booking row together with its current event details."""
    event_row = connection.execute(
        EVENT_BY_ID_SQL, (row["event_id"],)
    ).fetchone()
    if event_row is None:  # pragma: no cover - protected by the foreign key
        raise EventNotFoundError("Event not found")

    return BookingOut(
        id=row["id"],
        user_id=row["user_id"],
        event_id=row["event_id"],
        tickets=row["tickets"],
        unit_price=from_cents(row["unit_price_cents"]),
        total_price=from_cents(row["total_price_cents"]),
        status=row["status"],
        booked_at=row["booked_at"],
        cancelled_at=row["cancelled_at"],
        event=row_to_event(event_row),
    )


def book_event(
    database_path, *, user_id: int, event_id: int, tickets: int
) -> BookingOut:
    """Create a confirmed booking and decrement remaining inventory atomically."""
    now = utc_now_iso()

    with transaction(database_path) as connection:
        event_row = connection.execute(EVENT_BY_ID_SQL, (event_id,)).fetchone()
        if event_row is None:
            raise EventNotFoundError("Event not found")

        event: EventOut = row_to_event(event_row)
        if event.starts_at <= now:
            raise EventAlreadyStartedError("This event has already started")
        if event.seats_available == 0:
            raise EventSoldOutError("This event is sold out")
        if tickets > event.seats_available:
            raise InsufficientSeatsError(
                "Not enough seats available for this booking"
            )

        cursor = connection.execute(
            """
            UPDATE events
               SET seats_available = seats_available - ?,
                   updated_at = ?
             WHERE id = ? AND seats_available >= ?
            """,
            (tickets, now, event_id, tickets),
        )
        if cursor.rowcount != 1:  # pragma: no cover - defensive invariant guard
            raise InsufficientSeatsError(
                "Not enough seats available for this booking"
            )

        unit_price_cents = event_row["price_cents"]
        booking_cursor = connection.execute(
            """
            INSERT INTO bookings (
                user_id, event_id, tickets, unit_price_cents,
                total_price_cents, status, booked_at
            ) VALUES (?, ?, ?, ?, ?, 'confirmed', ?)
            """,
            (
                user_id,
                event_id,
                tickets,
                unit_price_cents,
                unit_price_cents * tickets,
                now,
            ),
        )
        booking_row = connection.execute(
            BOOKING_BY_ID_SQL, (booking_cursor.lastrowid,)
        ).fetchone()
        if booking_row is None:  # pragma: no cover - insert just succeeded
            raise BookingServiceError("Booking could not be created")
        return booking_to_out(connection, booking_row)


def add_seats(database_path, *, event_id: int, seats: int) -> EventOut:
    """Increase an event's remaining inventory atomically (admin only)."""
    now = utc_now_iso()

    with transaction(database_path) as connection:
        existing = connection.execute(
            "SELECT id FROM events WHERE id = ?", (event_id,)
        ).fetchone()
        if existing is None:
            raise EventNotFoundError("Event not found")

        connection.execute(
            """
            UPDATE events
               SET seats_available = seats_available + ?,
                   updated_at = ?
             WHERE id = ?
            """,
            (seats, now, event_id),
        )
        updated = connection.execute(EVENT_BY_ID_SQL, (event_id,)).fetchone()
        if updated is None:  # pragma: no cover - update just succeeded
            raise EventNotFoundError("Event not found")

    return row_to_event(updated)


class BookingNotFoundError(BookingServiceError):
    pass


class BookingAlreadyCancelledError(BookingServiceError):
    pass


def list_user_bookings(database_path, *, user_id: int) -> list[BookingOut]:
    """Return the caller's confirmed and cancelled bookings, newest first."""
    connection = connect(database_path)
    try:
        rows = connection.execute(
            f"""
            SELECT {BOOKING_COLUMNS}
              FROM bookings
             WHERE user_id = ?
             ORDER BY booked_at DESC, id DESC
            """,
            (user_id,),
        ).fetchall()
        return [booking_to_out(connection, row) for row in rows]
    finally:
        connection.close()


def cancel_booking(database_path, *, user_id: int, booking_id: int) -> BookingOut:
    """Cancel an owner's confirmed booking and restore its seats exactly once."""
    now = utc_now_iso()

    with transaction(database_path) as connection:
        booking_row = connection.execute(
            BOOKING_BY_ID_SQL,
            (booking_id,),
        ).fetchone()
        if booking_row is None or booking_row["user_id"] != user_id:
            # Hide other users' booking IDs instead of revealing their existence.
            raise BookingNotFoundError("Booking not found")
        if booking_row["status"] == "cancelled":
            raise BookingAlreadyCancelledError("Booking is already cancelled")

        event_row = connection.execute(
            EVENT_BY_ID_SQL, (booking_row["event_id"],)
        ).fetchone()
        if event_row is None:  # pragma: no cover - foreign key guarantees this
            raise BookingNotFoundError("Booking not found")
        if event_row["starts_at"] <= now:
            raise EventAlreadyStartedError("This event has already started")

        cursor = connection.execute(
            """
            UPDATE bookings
               SET status = 'cancelled', cancelled_at = ?
             WHERE id = ? AND status = 'confirmed'
            """,
            (now, booking_id),
        )
        if cursor.rowcount != 1:  # pragma: no cover - transaction lock guard
            raise BookingAlreadyCancelledError("Booking is already cancelled")

        connection.execute(
            """
            UPDATE events
               SET seats_available = seats_available + ?,
                   updated_at = ?
             WHERE id = ?
            """,
            (booking_row["tickets"], now, booking_row["event_id"]),
        )

        updated = connection.execute(BOOKING_BY_ID_SQL, (booking_id,)).fetchone()
        if updated is None:  # pragma: no cover - update just succeeded
            raise BookingNotFoundError("Booking not found")
        return booking_to_out(connection, updated)
