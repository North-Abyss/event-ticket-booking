"""Thin event HTTP routes; business rules live in services."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from ..auth import get_current_user, require_admin
from ..schemas import (
    AddSeatsRequest,
    BookRequest,
    BookingOut,
    EventCreate,
    EventOut,
    EventSearchParams,
    EventUpdate,
    UserOut,
)
from ..services import bookings as booking_service
from ..services import events as event_service
from ..services import search as search_service
from ..services.bookings import (
    BookingServiceError,
    EventAlreadyStartedError,
    EventSoldOutError,
    InsufficientSeatsError,
)
from ..services.events import (
    DuplicateEventCodeError,
    EventHasBookingsError,
    EventNotFoundError,
)

router = APIRouter(prefix="/api/events", tags=["events"])


def _raise_event_service_error(exc: Exception) -> None:
    if isinstance(exc, EventNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, DuplicateEventCodeError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, EventHasBookingsError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    raise exc


def _raise_booking_service_error(exc: BookingServiceError) -> None:
    if isinstance(exc, EventNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(
        exc, (EventAlreadyStartedError, EventSoldOutError, InsufficientSeatsError)
    ):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    raise exc


@router.get("", response_model=list[EventOut])
def list_events(
    request: Request,
    include_past: bool = False,
    current_user: UserOut = Depends(get_current_user),
) -> list[EventOut]:
    """List upcoming events; admins may include past events for cleanup."""
    if include_past and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return event_service.list_events(
        request.app.state.db_path, include_past=include_past
    )


@router.get("/search", response_model=list[EventOut])
def search_events(
    params: Annotated[EventSearchParams, Query()],
    request: Request,
    current_user: UserOut = Depends(get_current_user),
) -> list[EventOut]:
    """Search events by name, venue, category, date range, and price range."""
    include_past = params.wants_past
    if include_past and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return search_service.search_events(
        request.app.state.db_path, params, include_past=include_past
    )


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    request: Request,
    _admin: UserOut = Depends(require_admin),
) -> EventOut:
    """Create an event (admin only)."""
    try:
        return event_service.create_event(request.app.state.db_path, payload)
    except (EventNotFoundError, DuplicateEventCodeError, EventHasBookingsError) as exc:
        _raise_event_service_error(exc)


@router.put("/{event_id}", response_model=EventOut)
def update_event(
    event_id: int,
    payload: EventUpdate,
    request: Request,
    _admin: UserOut = Depends(require_admin),
) -> EventOut:
    """Update supplied event fields (admin only)."""
    try:
        return event_service.update_event(request.app.state.db_path, event_id, payload)
    except (EventNotFoundError, DuplicateEventCodeError, EventHasBookingsError) as exc:
        _raise_event_service_error(exc)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    request: Request,
    _admin: UserOut = Depends(require_admin),
) -> None:
    """Delete an event only when it has no booking history (admin only)."""
    try:
        event_service.delete_event(request.app.state.db_path, event_id)
    except (EventNotFoundError, DuplicateEventCodeError, EventHasBookingsError) as exc:
        _raise_event_service_error(exc)


@router.post(
    "/{event_id}/book",
    response_model=BookingOut,
    status_code=status.HTTP_201_CREATED,
)
def book_event(
    event_id: int,
    payload: BookRequest,
    request: Request,
    current_user: UserOut = Depends(get_current_user),
) -> BookingOut:
    """Book a whole number of seats for the authenticated attendee."""
    try:
        return booking_service.book_event(
            request.app.state.db_path,
            user_id=current_user.id,
            event_id=event_id,
            tickets=payload.tickets,
        )
    except (EventNotFoundError, BookingServiceError) as exc:
        _raise_booking_service_error(exc)


@router.post("/{event_id}/add-seats", response_model=EventOut)
def add_seats(
    event_id: int,
    payload: AddSeatsRequest,
    request: Request,
    _admin: UserOut = Depends(require_admin),
) -> EventOut:
    """Increase remaining inventory for an event (admin only)."""
    try:
        return booking_service.add_seats(
            request.app.state.db_path, event_id=event_id, seats=payload.seats
        )
    except EventNotFoundError as exc:
        _raise_booking_service_error(exc)
