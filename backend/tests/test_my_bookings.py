from __future__ import annotations

import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from tests.helpers import past_iso

MY_BOOKINGS_URL = "/api/bookings/me"
CANCEL_URL = "/api/bookings/{booking_id}/cancel"
BOOK_URL = "/api/events/{event_id}/book"


def book(client, headers, event_id: int, tickets: int = 1) -> dict:
    response = client.post(
        BOOK_URL.format(event_id=event_id),
        headers=headers,
        json={"tickets": tickets},
    )
    assert response.status_code == 201, response.text
    return response.json()


def seats_in_db(database_path, event_id: int) -> int:
    connection = sqlite3.connect(database_path)
    try:
        return connection.execute(
            "SELECT seats_available FROM events WHERE id = ?", (event_id,)
        ).fetchone()[0]
    finally:
        connection.close()


def booking_row(database_path, booking_id: int) -> tuple:
    connection = sqlite3.connect(database_path)
    try:
        return connection.execute(
            "SELECT status, cancelled_at FROM bookings WHERE id = ?", (booking_id,)
        ).fetchone()
    finally:
        connection.close()


def set_booked_at(database_path, booking_id: int, value: str) -> None:
    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            "UPDATE bookings SET booked_at = ? WHERE id = ?", (value, booking_id)
        )
        connection.commit()
    finally:
        connection.close()


def test_my_bookings_is_empty_for_a_new_user(client, attendee) -> None:
    response = client.get(MY_BOOKINGS_URL, headers=attendee["headers"])

    assert response.status_code == 200
    assert response.json() == []


def test_my_bookings_only_returns_the_callers_bookings(
    client, attendee, second_attendee, create_event
) -> None:
    event = create_event(event_code="MINE-1", price=12.5, seats_available=10)
    mine = book(client, attendee["headers"], event["id"], tickets=2)
    theirs = book(client, second_attendee["headers"], event["id"], tickets=1)

    response = client.get(MY_BOOKINGS_URL, headers=attendee["headers"])

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body] == [mine["id"]]
    assert all(item["id"] != theirs["id"] for item in body)
    assert body[0]["event"]["id"] == event["id"]


def test_my_bookings_are_newest_first_and_include_cancelled_records(
    client, attendee, create_event, settings
) -> None:
    event = create_event(event_code="ORDER-1", seats_available=10)
    first = book(client, attendee["headers"], event["id"])
    second = book(client, attendee["headers"], event["id"])
    set_booked_at(settings.database_path, first["id"], "2026-01-01T10:00:00Z")
    set_booked_at(settings.database_path, second["id"], "2026-02-01T10:00:00Z")

    cancelled = client.post(
        CANCEL_URL.format(booking_id=first["id"]), headers=attendee["headers"]
    )
    assert cancelled.status_code == 200

    response = client.get(MY_BOOKINGS_URL, headers=attendee["headers"])

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body] == [second["id"], first["id"]]
    statuses = {item["id"]: item["status"] for item in body}
    assert statuses[first["id"]] == "cancelled"
    assert statuses[second["id"]] == "confirmed"


def test_my_bookings_embeds_current_event_details_but_keeps_price_snapshot(
    client, attendee, admin_headers, create_event
) -> None:
    event = create_event(event_code="CURRENT-1", name="Original Name", price=20.0)
    booked = book(client, attendee["headers"], event["id"], tickets=2)

    update = client.put(
        f"/api/events/{event['id']}",
        headers=admin_headers,
        json={"name": "Renamed Event", "price": 99.0},
    )
    assert update.status_code == 200

    body = client.get(MY_BOOKINGS_URL, headers=attendee["headers"]).json()

    assert body[0]["id"] == booked["id"]
    assert body[0]["event"]["name"] == "Renamed Event"
    assert body[0]["unit_price"] == 20.0
    assert body[0]["total_price"] == 40.0


def test_my_bookings_requires_authentication(client) -> None:
    assert client.get(MY_BOOKINGS_URL).status_code == 401


def test_owner_can_cancel_a_confirmed_future_booking_and_restore_seats_once(
    client, attendee, create_event, settings
) -> None:
    event = create_event(event_code="CANCEL-1", seats_available=5)
    booked = book(client, attendee["headers"], event["id"], tickets=2)
    assert seats_in_db(settings.database_path, event["id"]) == 3

    response = client.post(
        CANCEL_URL.format(booking_id=booked["id"]), headers=attendee["headers"]
    )

    assert response.status_code == 200, response.text
    cancelled = response.json()
    assert cancelled["id"] == booked["id"]
    assert cancelled["status"] == "cancelled"
    assert cancelled["cancelled_at"]
    assert seats_in_db(settings.database_path, event["id"]) == 5
    assert booking_row(settings.database_path, booked["id"])[0] == "cancelled"


def test_double_cancel_is_rejected_without_restoring_seats_twice(
    client, attendee, create_event, settings
) -> None:
    event = create_event(event_code="DOUBLE-1", seats_available=5)
    booked = book(client, attendee["headers"], event["id"], tickets=2)

    first = client.post(
        CANCEL_URL.format(booking_id=booked["id"]), headers=attendee["headers"]
    )
    second = client.post(
        CANCEL_URL.format(booking_id=booked["id"]), headers=attendee["headers"]
    )

    assert first.status_code == 200
    assert second.status_code == 409
    assert "cancel" in second.json()["detail"].lower()
    assert seats_in_db(settings.database_path, event["id"]) == 5


@pytest.mark.parametrize("other", ["second_attendee", "admin_headers"])
def test_non_owner_cannot_cancel_and_booking_is_unchanged(
    client, attendee, create_event, settings, request, other: str
) -> None:
    event = create_event(event_code="OTHER-1", seats_available=5)
    booked = book(client, attendee["headers"], event["id"], tickets=2)
    other_headers = request.getfixturevalue(other)
    if isinstance(other_headers, dict) and "headers" in other_headers:
        other_headers = other_headers["headers"]

    response = client.post(
        CANCEL_URL.format(booking_id=booked["id"]), headers=other_headers
    )

    assert response.status_code == 404
    assert seats_in_db(settings.database_path, event["id"]) == 3
    assert booking_row(settings.database_path, booked["id"])[0] == "confirmed"


def test_cancel_after_the_event_started_is_a_conflict(
    client, attendee, admin_headers, create_event, settings
) -> None:
    event = create_event(event_code="STARTED-1", seats_available=5)
    booked = book(client, attendee["headers"], event["id"], tickets=2)

    update = client.put(
        f"/api/events/{event['id']}",
        headers=admin_headers,
        json={"starts_at": past_iso(1)},
    )
    assert update.status_code == 200, update.text

    response = client.post(
        CANCEL_URL.format(booking_id=booked["id"]), headers=attendee["headers"]
    )

    assert response.status_code == 409
    assert "started" in response.json()["detail"].lower()
    assert seats_in_db(settings.database_path, event["id"]) == 3
    assert booking_row(settings.database_path, booked["id"])[0] == "confirmed"


def test_cancel_unknown_booking_is_not_found_and_requires_auth(client, attendee) -> None:
    unknown = client.post(
        CANCEL_URL.format(booking_id=999999), headers=attendee["headers"]
    )
    unauthenticated = client.post(CANCEL_URL.format(booking_id=999999))

    assert unknown.status_code == 404
    assert unauthenticated.status_code == 401


def test_event_with_a_cancelled_booking_still_cannot_be_deleted(
    client, attendee, admin_headers, create_event
) -> None:
    event = create_event(event_code="HISTORY-1", seats_available=5)
    booked = book(client, attendee["headers"], event["id"], tickets=1)
    cancelled = client.post(
        CANCEL_URL.format(booking_id=booked["id"]), headers=attendee["headers"]
    )
    assert cancelled.status_code == 200

    deleted = client.delete(f"/api/events/{event['id']}", headers=admin_headers)

    assert deleted.status_code == 409


def test_concurrent_double_cancel_only_restores_seats_once(
    client, attendee, create_event, settings
) -> None:
    event = create_event(event_code="CANCEL-RACE", seats_available=4)
    booked = book(client, attendee["headers"], event["id"], tickets=3)
    assert seats_in_db(settings.database_path, event["id"]) == 1

    barrier = threading.Barrier(2)

    def attempt() -> int:
        barrier.wait(timeout=10)
        return client.post(
            CANCEL_URL.format(booking_id=booked["id"]), headers=attendee["headers"]
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(lambda _: attempt(), range(2)))

    assert statuses.count(200) == 1
    assert statuses.count(409) == 1
    assert seats_in_db(settings.database_path, event["id"]) == 4
    assert booking_row(settings.database_path, booked["id"])[0] == "cancelled"
