"""Pydantic request and response schemas."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

EVENT_CODE_RE = re.compile(r"^[A-Za-z0-9_-]{3,32}$")
TWO_DECIMAL_PLACES = Decimal("0.01")


def _strip_text(value):
    return value.strip() if isinstance(value, str) else value


def _empty_text_to_none(value):
    return value or None


def _normalize_event_code(value):
    if not isinstance(value, str):
        return value
    normalized = value.strip().upper()
    if not EVENT_CODE_RE.fullmatch(normalized):
        raise ValueError("event_code must be 3-32 letters, digits, '-' or '_'")
    return normalized


def _validate_price(value: Decimal) -> Decimal:
    if not value.is_finite() or value < 0:
        raise ValueError("price must be a finite non-negative number")
    if value != value.quantize(TWO_DECIMAL_PLACES):
        raise ValueError("price must have at most two decimal places")
    return value.quantize(TWO_DECIMAL_PLACES)


EventCode = Annotated[str, BeforeValidator(_normalize_event_code)]
NameText = Annotated[str, BeforeValidator(_strip_text), Field(min_length=1, max_length=150)]
CategoryText = Annotated[
    str, BeforeValidator(_strip_text), Field(min_length=1, max_length=50)
]
PriceDecimal = Annotated[
    Decimal, Field(ge=0), AfterValidator(_validate_price)
]
WholeSeats = Annotated[int, Field(strict=True, ge=0)]
PositiveSeats = Annotated[int, Field(strict=True, ge=1)]


class _CredentialsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def strip_email(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).lower()


class RegisterRequest(_CredentialsRequest):
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=100)

    @field_validator("full_name", mode="before")
    @classmethod
    def strip_full_name(cls, value):
        return value.strip() if isinstance(value, str) else value


class LoginRequest(_CredentialsRequest):
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: Literal["user", "admin"]
    created_at: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserOut


class EventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_code: EventCode
    name: NameText
    venue: NameText
    category: CategoryText
    starts_at: AwareDatetime
    price: PriceDecimal
    seats_available: WholeSeats


class EventUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_code: EventCode | None = None
    name: NameText | None = None
    venue: NameText | None = None
    category: CategoryText | None = None
    starts_at: AwareDatetime | None = None
    price: PriceDecimal | None = None
    seats_available: WholeSeats | None = None

    @model_validator(mode="after")
    def require_at_least_one_non_null_field(self) -> "EventUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class EventOut(BaseModel):
    id: int
    event_code: str
    name: str
    venue: str
    category: str
    starts_at: str
    price: float
    seats_available: int
    created_at: str
    updated_at: str


class EventSearchParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=150)
    venue: str | None = Field(default=None, max_length=150)
    category: str | None = Field(default=None, max_length=50)
    start_from: AwareDatetime | None = None
    start_to: AwareDatetime | None = None
    min_price: PriceDecimal | None = None
    max_price: PriceDecimal | None = None
    upcoming: bool = True
    include_past: bool = False

    @field_validator("name", "venue", "category", mode="before")
    @classmethod
    def clean_text_filters(cls, value):
        return _empty_text_to_none(_strip_text(value))

    @model_validator(mode="after")
    def validate_ranges(self) -> "EventSearchParams":
        if self.start_from and self.start_to and self.start_from > self.start_to:
            raise ValueError("start_from must be before or equal to start_to")
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("min_price must be less than or equal to max_price")
        return self

    @property
    def wants_past(self) -> bool:
        return self.include_past or not self.upcoming


class BookRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tickets: PositiveSeats


class AddSeatsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seats: PositiveSeats


class BookingOut(BaseModel):
    id: int
    user_id: int
    event_id: int
    tickets: int
    unit_price: float
    total_price: float
    status: Literal["confirmed", "cancelled"]
    booked_at: str
    cancelled_at: str | None
    event: EventOut
