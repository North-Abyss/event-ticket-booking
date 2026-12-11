from __future__ import annotations

import sqlite3

import pytest

from app.database import transaction
from app.utils import utc_now_iso
from tests.helpers import future_iso, past_iso


def event_payload(**overrides) -> dict:
    payload = {
        "event_code": "JAZZ-2026",
        "name": "Winter Jazz Night",
        "venue": "Blue Hall",
        "category": "concert",
        "starts_at": future_iso(14),
        "price": 49.99,
        "seats_available": 100,
    }
    payload.update(overrides)
    return payload


def test_admin_can_create_an_event(client, admin_headers) -> None:
    response = client.post(
        "/api/events",
        headers=admin_headers,
        json={
            "event_code": " jazz-2026 ",
            "name": "  Winter Jazz Night  ",
            "venue": "  Blue Hall ",
            "category": " concert ",
            "starts_at": future_iso(14),
            "price": 49.99,
            "seats_available": 100,
        },
    )

    assert response.status_code == 201
    event = response.json()
    assert event["event_code"] == "JAZZ-2026"
    assert event["name"] == "Winter Jazz Night"
    assert event["venue"] == "Blue Hall"
    assert event["category"] == "concert"
    assert event["price"] == 49.99
    assert event["seats_available"] == 100
    assert event["created_at"]
    assert event["updated_at"]


def test_create_rejects_duplicate_event_code_case_insensitively(client, admin_headers) -> None:
    first = client.post("/api/events", headers=admin_headers, json=event_payload(event_code="DUP-1"))
    assert first.status_code == 201

    second = client.post(
        "/api/events",
        headers=admin_headers,
        json=event_payload(event_code="dup-1", name="Another Event"),
    )

    assert second.status_code == 409
    assert "event code" in second.json()["detail"].lower()


def test_create_requires_an_admin(client, user_headers) -> None:
    assert client.post("/api/events", json=event_payload()).status_code == 401
    assert (
        client.post("/api/events", headers=user_headers, json=event_payload()).status_code == 403
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"event_code": "ab"},
        {"event_code": "bad code"},
        {"event_code": "A" * 33},
        {"name": "   "},
        {"venue": ""},
        {"category": "  "},
        {"starts_at": "2027-01-01T10:00:00"},
        {"price": -1},
        {"price": 10.999},
        {"seats_available": -1},
        {"seats_available": 1.5},
        {"seats_available": True},
        {"name": None},
        {"unexpected": "field"},
    ],
)
def test_create_rejects_invalid_payloads(client, admin_headers, overrides: dict) -> None:
    response = client.post("/api/events", headers=admin_headers, json=event_payload(**overrides))

    assert response.status_code == 422


def test_list_returns_upcoming_events_sorted_and_includes_sold_out(
    client, create_event, user_headers
) -> None:
    past = create_event(event_code="PAST-1", starts_at=past_iso(2))
    later = create_event(event_code="LATER-1", starts_at=future_iso(10))
    sooner_sold_out = create_event(
        event_code="SOON-1", starts_at=future_iso(2), seats_available=0
    )

    response = client.get("/api/events", headers=user_headers)

    assert response.status_code == 200
    codes = [event["event_code"] for event in response.json()]
    assert codes == ["SOON-1", "LATER-1"]
    assert past["event_code"] not in codes
    assert sooner_sold_out["seats_available"] == 0


def test_list_requires_authentication(client) -> None:
    assert client.get("/api/events").status_code == 401


def test_include_past_is_admin_only(client, admin_headers, user_headers, create_event) -> None:
    past = create_event(event_code="PAST-ONLY", starts_at=past_iso(3))

    forbidden = client.get("/api/events?include_past=true", headers=user_headers)
    allowed = client.get("/api/events?include_past=true", headers=admin_headers)

    assert forbidden.status_code == 403
    assert allowed.status_code == 200
    assert past["id"] in [event["id"] for event in allowed.json()]


def test_admin_can_partially_update_an_event(client, admin_headers, create_event) -> None:
    event = create_event(event_code="UPDATE-1", name="Old Name", price=50.0)

    response = client.put(
        f"/api/events/{event['id']}",
        headers=admin_headers,
        json={"name": "New Name", "price": 75.5, "event_code": "new-code"},
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == "New Name"
    assert updated["price"] == 75.5
    assert updated["event_code"] == "NEW-CODE"
    assert updated["venue"] == event["venue"]
    assert updated["seats_available"] == event["seats_available"]


def test_update_rejects_duplicate_event_code_and_leaves_event_unchanged(
    client, admin_headers, create_event
) -> None:
    first = create_event(event_code="TAKEN-1")
    second = create_event(event_code="SECOND-1", name="Second Event")

    response = client.put(
        f"/api/events/{second['id']}",
        headers=admin_headers,
        json={"event_code": first["event_code"].lower()},
    )

    assert response.status_code == 409
    unchanged = client.get("/api/events?include_past=true", headers=admin_headers).json()
    second_now = next(event for event in unchanged if event["id"] == second["id"])
    assert second_now["event_code"] == "SECOND-1"


def test_update_rejects_empty_or_unknown_fields(client, admin_headers, create_event) -> None:
    event = create_event()

    empty = client.put(f"/api/events/{event['id']}", headers=admin_headers, json={})
    unknown = client.put(
        f"/api/events/{event['id']}",
        headers=admin_headers,
        json={"not_a_field": "value"},
    )

    assert empty.status_code == 422
    assert unknown.status_code == 422


def test_update_requires_admin_and_known_event(client, admin_headers, user_headers, create_event) -> None:
    event = create_event()

    assert (
        client.put(f"/api/events/{event['id']}", headers=user_headers, json={"name": "Nope"})
        .status_code
        == 403
    )
    assert (
        client.put("/api/events/999999", headers=admin_headers, json={"name": "Nope"}).status_code
        == 404
    )


def test_admin_can_delete_an_event_without_bookings(client, admin_headers, create_event) -> None:
    event = create_event()

    deleted = client.delete(f"/api/events/{event['id']}", headers=admin_headers)
    missing = client.delete(f"/api/events/{event['id']}", headers=admin_headers)

    assert deleted.status_code == 204
    assert missing.status_code == 404


def test_delete_is_blocked_when_event_has_bookings(
    client, admin_headers, create_event, settings
) -> None:
    event = create_event(event_code="BOOKED-1", price=25.0)
    connection = sqlite3.connect(settings.database_path)
    try:
        user_id = connection.execute("SELECT id FROM users LIMIT 1").fetchone()[0]
    finally:
        connection.close()

    with transaction(settings.database_path) as connection:
        connection.execute(
            """
            INSERT INTO bookings (
                user_id, event_id, tickets, unit_price_cents,
                total_price_cents, status, booked_at
            ) VALUES (?, ?, 2, 2500, 5000, 'confirmed', ?)
            """,
            (user_id, event["id"], utc_now_iso()),
        )

    response = client.delete(f"/api/events/{event['id']}", headers=admin_headers)

    assert response.status_code == 409
    assert "booking" in response.json()["detail"].lower()


def test_delete_requires_admin_and_known_event(client, user_headers, admin_headers, create_event) -> None:
    event = create_event()

    assert client.delete(f"/api/events/{event['id']}", headers=user_headers).status_code == 403
    assert client.delete("/api/events/999999", headers=admin_headers).status_code == 404
