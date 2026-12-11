from __future__ import annotations

import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from tests.helpers import future_iso, past_iso

BOOK_URL = "/api/events/{event_id}/book"
ADD_SEATS_URL = "/api/events/{event_id}/add-seats"


def booking_payload(**overrides) -> dict:
    payload = {"tickets": 2}
    payload.update(overrides)
    return payload


def seats_in_db(database_path, event_id: int) -> int:
    connection = sqlite3.connect(database_path)
    try:
        return connection.execute(
            "SELECT seats_available FROM events WHERE id = ?", (event_id,)
        ).fetchone()[0]
    finally:
        connection.close()


def booking_rows(database_path) -> list[tuple]:
    connection = sqlite3.connect(database_path)
    try:
        return connection.execute(
            "SELECT event_id, user_id, tickets, unit_price_cents, total_price_cents, "
            "status, booked_at, cancelled_at FROM bookings ORDER BY id"
        ).fetchall()
    finally:
        connection.close()


def test_booking_decrements_seats_and_snapshots_the_price(
    client, attendee, create_event, settings
) -> None:
    event = create_event(event_code="BOOK-1", price=49.99, seats_available=10)

    response = client.post(
        BOOK_URL.format(event_id=event["id"]),
        headers=attendee["headers"],
        json=booking_payload(tickets=3),
    )

    assert response.status_code == 201, response.text
    booking = response.json()
    assert booking["user_id"] == attendee["user"]["id"]
    assert booking["event_id"] == event["id"]
    assert booking["tickets"] == 3
    assert booking["unit_price"] == 49.99
    assert booking["total_price"] == 149.97
    assert booking["status"] == "confirmed"
    assert booking["booked_at"]
    assert booking["cancelled_at"] is None
    assert booking["event"]["id"] == event["id"]
    assert booking["event"]["seats_available"] == 7
    assert seats_in_db(settings.database_path, event["id"]) == 7

    rows = booking_rows(settings.database_path)
    assert len(rows) == 1
    assert rows[0][2] == 3
    assert rows[0][3] == 4999
    assert rows[0][4] == 14997


@pytest.mark.parametrize(
    "overrides",
    [
        {"tickets": 0},
        {"tickets": -1},
        {"tickets": 1.5},
        {"tickets": True},
        {"tickets": "2"},
        {},
        {"tickets": None},
        {"tickets": 1, "unexpected": "field"},
    ],
)
def test_booking_rejects_invalid_ticket_counts_without_touching_seats(
    client, attendee, create_event, settings, overrides: dict
) -> None:
    event = create_event(event_code="INVALID-1", seats_available=10)

    response = client.post(
        BOOK_URL.format(event_id=event["id"]),
        headers=attendee["headers"],
        json=overrides,
    )

    assert response.status_code == 422
    assert seats_in_db(settings.database_path, event["id"]) == 10
    assert booking_rows(settings.database_path) == []


def test_booking_more_than_remaining_is_a_conflict_and_preserves_inventory(
    client, attendee, create_event, settings
) -> None:
    event = create_event(event_code="FEW-1", seats_available=2)

    response = client.post(
        BOOK_URL.format(event_id=event["id"]),
        headers=attendee["headers"],
        json=booking_payload(tickets=3),
    )

    assert response.status_code == 409
    assert "seat" in response.json()["detail"].lower()
    assert seats_in_db(settings.database_path, event["id"]) == 2
    assert booking_rows(settings.database_path) == []


def test_booking_a_sold_out_event_is_a_conflict(
    client, attendee, create_event, settings
) -> None:
    event = create_event(event_code="SOLD-1", seats_available=0)

    response = client.post(
        BOOK_URL.format(event_id=event["id"]),
        headers=attendee["headers"],
        json=booking_payload(tickets=1),
    )

    assert response.status_code == 409
    assert "sold out" in response.json()["detail"].lower()
    assert seats_in_db(settings.database_path, event["id"]) == 0


def test_booking_a_past_event_is_a_conflict(client, attendee, create_event, settings) -> None:
    event = create_event(event_code="PAST-BOOK", starts_at=past_iso(1), seats_available=5)

    response = client.post(
        BOOK_URL.format(event_id=event["id"]),
        headers=attendee["headers"],
        json=booking_payload(tickets=1),
    )

    assert response.status_code == 409
    assert "started" in response.json()["detail"].lower()
    assert seats_in_db(settings.database_path, event["id"]) == 5
    assert booking_rows(settings.database_path) == []


def test_booking_unknown_event_is_not_found(client, attendee) -> None:
    response = client.post(
        BOOK_URL.format(event_id=999999),
        headers=attendee["headers"],
        json=booking_payload(),
    )

    assert response.status_code == 404


def test_booking_requires_authentication(client, create_event) -> None:
    event = create_event()

    response = client.post(
        BOOK_URL.format(event_id=event["id"]),
        json=booking_payload(),
    )

    assert response.status_code == 401


def test_later_price_change_does_not_alter_existing_totals(
    client, attendee, admin_headers, create_event, settings
) -> None:
    event = create_event(event_code="SNAP-1", price=40.0, seats_available=10)
    booked = client.post(
        BOOK_URL.format(event_id=event["id"]),
        headers=attendee["headers"],
        json=booking_payload(tickets=2),
    )
    assert booked.status_code == 201

    update = client.put(
        f"/api/events/{event['id']}",
        headers=admin_headers,
        json={"price": 99.0},
    )
    assert update.status_code == 200
    assert update.json()["price"] == 99.0

    rows = booking_rows(settings.database_path)
    assert rows[0][3] == 4000
    assert rows[0][4] == 8000


def test_admin_can_add_seats_and_reopen_a_sold_out_event(
    client, admin_headers, user_headers, create_event, settings
) -> None:
    event = create_event(event_code="ADD-1", seats_available=0)

    forbidden = client.post(
        ADD_SEATS_URL.format(event_id=event["id"]),
        headers=user_headers,
        json={"seats": 5},
    )
    assert forbidden.status_code == 403

    response = client.post(
        ADD_SEATS_URL.format(event_id=event["id"]),
        headers=admin_headers,
        json={"seats": 5},
    )

    assert response.status_code == 200, response.text
    assert response.json()["seats_available"] == 5
    assert seats_in_db(settings.database_path, event["id"]) == 5

    reopened = client.post(
        BOOK_URL.format(event_id=event["id"]),
        headers=user_headers,
        json=booking_payload(tickets=1),
    )
    assert reopened.status_code == 201


@pytest.mark.parametrize(
    "payload",
    [
        {"seats": 0},
        {"seats": -3},
        {"seats": 2.5},
        {"seats": True},
        {"seats": "10"},
        {},
        {"seats": None},
        {"seats": 1, "unexpected": "field"},
    ],
)
def test_add_seats_rejects_invalid_payloads(
    client, admin_headers, create_event, settings, payload: dict
) -> None:
    event = create_event(event_code="ADD-BAD", seats_available=4)

    response = client.post(
        ADD_SEATS_URL.format(event_id=event["id"]),
        headers=admin_headers,
        json=payload,
    )

    assert response.status_code == 422
    assert seats_in_db(settings.database_path, event["id"]) == 4


def test_add_seats_unknown_event_is_not_found_and_requires_admin(client, admin_headers) -> None:
    assert (
        client.post(
            ADD_SEATS_URL.format(event_id=999999),
            headers=admin_headers,
            json={"seats": 5},
        ).status_code
        == 404
    )
    assert (
        client.post(
            ADD_SEATS_URL.format(event_id=999999),
            json={"seats": 5},
        ).status_code
        == 401
    )


def test_concurrent_bookings_for_the_last_seat_only_one_wins(
    client, attendee, second_attendee, create_event, settings
) -> None:
    event = create_event(event_code="RACE-1", seats_available=1)
    participants = [
        attendee["headers"],
        second_attendee["headers"],
        attendee["headers"],
        second_attendee["headers"],
    ]
    barrier = threading.Barrier(len(participants))

    def attempt(headers: dict[str, str]) -> int:
        barrier.wait(timeout=10)
        return client.post(
            BOOK_URL.format(event_id=event["id"]),
            headers=headers,
            json=booking_payload(tickets=1),
        ).status_code

    with ThreadPoolExecutor(max_workers=len(participants)) as pool:
        statuses = list(pool.map(attempt, participants))

    assert statuses.count(201) == 1
    assert statuses.count(409) == len(participants) - 1
    assert seats_in_db(settings.database_path, event["id"]) == 0
    assert len(booking_rows(settings.database_path)) == 1
