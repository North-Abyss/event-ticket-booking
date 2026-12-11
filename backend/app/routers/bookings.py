"""Thin booking HTTP routes; business rules live in services."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from ..auth import get_current_user
from ..schemas import BookingOut, UserOut
from ..services import bookings as booking_service
from ..services.bookings import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    BookingServiceError,
    EventAlreadyStartedError,
)

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


def _raise_service_error(exc: BookingServiceError) -> None:
    if isinstance(exc, BookingNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, (BookingAlreadyCancelledError, EventAlreadyStartedError)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    raise exc


@router.get("/me", response_model=list[BookingOut])
def my_bookings(
    request: Request,
    current_user: UserOut = Depends(get_current_user),
) -> list[BookingOut]:
    """List the authenticated attendee's booking history, newest first."""
    return booking_service.list_user_bookings(
        request.app.state.db_path, user_id=current_user.id
    )


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    request: Request,
    current_user: UserOut = Depends(get_current_user),
) -> BookingOut:
    """Cancel one of the caller's confirmed future bookings."""
    try:
        return booking_service.cancel_booking(
            request.app.state.db_path,
            user_id=current_user.id,
            booking_id=booking_id,
        )
    except BookingServiceError as exc:
        _raise_service_error(exc)
