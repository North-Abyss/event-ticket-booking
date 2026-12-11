from __future__ import annotations

import pytest

from tests.helpers import future_iso, past_iso

SEARCH_URL = "/api/events/search"


@pytest.fixture
def catalogue(create_event) -> dict:
    return {
        "jazz": create_event(
            event_code="JAZZ-1",
            name="Winter Jazz Night",
            venue="Blue Hall",
            category="concert",
            price=50.0,
            starts_at=future_iso(10),
        ),
        "summit": create_event(
            event_code="SUMMIT-1",
            name="Tech Summit",
            venue="Convention Center",
            category="conference",
            price=200.0,
            starts_at=future_iso(20),
        ),
        "workshop": create_event(
            event_code="WORK-1",
            name="Stage Lighting Workshop",
            venue="Blue Hall",
            category="workshop",
            price=25.0,
            starts_at=future_iso(3),
        ),
        "past": create_event(
            event_code="PAST-1",
            name="Old Jazz Gala",
            venue="Blue Hall",
            category="concert",
            price=10.0,
            starts_at=past_iso(2),
        ),
        "percent": create_event(
            event_code="PCT-1",
            name="100% Live",
            venue="Percent Hall",
            category="concert",
            price=30.0,
            starts_at=future_iso(5),
        ),
        "percent_decoy": create_event(
            event_code="PCT-2",
            name="100X Live",
            venue="Percent Hall",
            category="concert",
            price=30.0,
            starts_at=future_iso(6),
        ),
        "underscore": create_event(
            event_code="UND-1",
            name="A_B Special",
            venue="Symbol Hall",
            category="theatre",
            price=40.0,
            starts_at=future_iso(7),
        ),
        "underscore_decoy": create_event(
            event_code="UND-2",
            name="AXB Special",
            venue="Symbol Hall",
            category="theatre",
            price=40.0,
            starts_at=future_iso(8),
        ),
    }


def search(client, headers, **params):
    response = client.get(SEARCH_URL, headers=headers, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def codes(events: list[dict]) -> set[str]:
    return {event["event_code"] for event in events}


def test_search_by_name_is_partial_and_case_insensitive(client, user_headers, catalogue) -> None:
    results = search(client, user_headers, name="jAzZ")

    assert codes(results) == {"JAZZ-1"}
    assert "PAST-1" not in codes(results)


def test_search_by_venue_and_category(client, user_headers, catalogue) -> None:
    venue_results = search(client, user_headers, venue="blue hall")
    category_results = search(client, user_headers, category="CONCERT")
    partial_category = search(client, user_headers, category="conc")

    assert codes(venue_results) == {"JAZZ-1", "WORK-1"}
    assert [event["event_code"] for event in venue_results] == ["WORK-1", "JAZZ-1"]
    assert codes(category_results) == {"JAZZ-1", "PCT-1", "PCT-2"}
    assert partial_category == []


def test_search_date_range_is_inclusive(client, user_headers, catalogue) -> None:
    jazz = catalogue["jazz"]

    results = search(
        client,
        user_headers,
        start_from=jazz["starts_at"],
        start_to=jazz["starts_at"],
    )

    assert codes(results) == {"JAZZ-1"}


def test_search_price_range_is_inclusive(client, user_headers, catalogue) -> None:
    results = search(client, user_headers, min_price=25, max_price=50)

    assert codes(results) == {"JAZZ-1", "WORK-1", "PCT-1", "PCT-2", "UND-1", "UND-2"}


def test_search_combines_filters_with_and(client, user_headers, catalogue) -> None:
    results = search(
        client,
        user_headers,
        venue="Blue Hall",
        category="workshop",
        max_price=30,
    )

    assert codes(results) == {"WORK-1"}


def test_search_no_matches_returns_empty_list(client, user_headers, catalogue) -> None:
    assert search(client, user_headers, name="nothing-matches") == []


def test_search_treats_like_wildcards_literally(client, user_headers, catalogue) -> None:
    percent = search(client, user_headers, name="100%")
    underscore = search(client, user_headers, name="A_B")

    assert codes(percent) == {"PCT-1"}
    assert codes(underscore) == {"UND-1"}


@pytest.mark.parametrize(
    "params",
    [
        {"min_price": 100, "max_price": 50},
        {"start_from": future_iso(10), "start_to": future_iso(3)},
        {"min_price": "not-a-price"},
        {"start_from": "not-a-date"},
    ],
)
def test_search_rejects_invalid_ranges_and_types(client, user_headers, params: dict) -> None:
    response = client.get(SEARCH_URL, headers=user_headers, params=params)

    assert response.status_code == 422


def test_search_requires_authentication(client, catalogue) -> None:
    assert client.get(SEARCH_URL).status_code == 401


def test_search_excludes_past_by_default_and_lets_admins_opt_in(
    client, user_headers, admin_headers, catalogue
) -> None:
    default = search(client, user_headers)
    admin_past = search(client, admin_headers, include_past=True)
    admin_upcoming_false = search(client, admin_headers, upcoming="false")

    assert "PAST-1" not in codes(default)
    assert "PAST-1" in codes(admin_past)
    assert "PAST-1" in codes(admin_upcoming_false)


def test_non_admin_cannot_request_past_events(client, user_headers, catalogue) -> None:
    include_past = client.get(
        SEARCH_URL, headers=user_headers, params={"include_past": "true"}
    )
    upcoming_false = client.get(
        SEARCH_URL, headers=user_headers, params={"upcoming": "false"}
    )

    assert include_past.status_code == 403
    assert upcoming_false.status_code == 403
