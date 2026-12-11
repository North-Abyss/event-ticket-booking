"""Money conversion helpers.

Prices are stored as integer cents so bookings never introduce floating-point errors.
"""

from __future__ import annotations

from decimal import Decimal


def to_cents(price: Decimal) -> int:
    """Convert a validated two-decimal price to integer cents."""
    cents = price * 100
    if cents != cents.to_integral_value():
        raise ValueError("Price must have at most two decimal places")
    return int(cents)


def from_cents(cents: int) -> float:
    """Expose stored cents as a JSON-friendly price number."""
    return float(Decimal(cents) / 100)
