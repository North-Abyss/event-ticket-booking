"""Event search/filter business rules."""

from __future__ import annotations

from ..database import connect
from ..money import to_cents
from ..schemas import EventOut, EventSearchParams
from ..utils import to_iso_utc, utc_now_iso
from .events import EVENT_SELECT_SQL, row_to_event


def _like_pattern(value: str) -> str:
    """Escape LIKE metacharacters so user input matches literally."""
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def search_events(
    database_path,
    params: EventSearchParams,
    *,
    include_past: bool,
) -> list[EventOut]:
    clauses: list[str] = []
    values: list = []

    if params.name:
        clauses.append("name LIKE ? ESCAPE '\\'")
        values.append(_like_pattern(params.name))
    if params.venue:
        clauses.append("venue LIKE ? ESCAPE '\\'")
        values.append(_like_pattern(params.venue))
    if params.category:
        clauses.append("category = ? COLLATE NOCASE")
        values.append(params.category)
    if params.start_from:
        clauses.append("starts_at >= ?")
        values.append(to_iso_utc(params.start_from))
    if params.start_to:
        clauses.append("starts_at <= ?")
        values.append(to_iso_utc(params.start_to))
    if params.min_price is not None:
        clauses.append("price_cents >= ?")
        values.append(to_cents(params.min_price))
    if params.max_price is not None:
        clauses.append("price_cents <= ?")
        values.append(to_cents(params.max_price))
    if not include_past:
        clauses.append("starts_at > ?")
        values.append(utc_now_iso())

    sql = EVENT_SELECT_SQL
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY starts_at ASC, id ASC"

    connection = connect(database_path)
    try:
        rows = connection.execute(sql, tuple(values)).fetchall()
    finally:
        connection.close()

    return [row_to_event(row) for row in rows]
