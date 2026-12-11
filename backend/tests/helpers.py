from __future__ import annotations

from datetime import datetime, timedelta, timezone


def future_iso(days: int = 7) -> str:
    value = datetime.now(timezone.utc) + timedelta(days=days)
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def past_iso(days: int = 1) -> str:
    return future_iso(-days)
