from fastapi import APIRouter, Request
from pydantic import Field

from .auth import User
from .booking_service import Booking, cancel_booking, list_user_bookings, reserve_tickets
from .common import utc_stamp
from .schemas import Input, ResourceId

router = APIRouter(prefix="/api", tags=["bookings"])


class TicketQuantity(Input):
    tickets: int = Field(ge=1, le=1_000_000, strict=True)


@router.post("/events/{event_id}/book", status_code=201)
def book(event_id: ResourceId, body: TicketQuantity, request: Request, user: User) -> Booking:
    now = utc_stamp(request.app.state.clock())
    return reserve_tickets(request.app.state.database, event_id, user.id, body.tickets, now)


@router.get("/bookings/me")
def my_bookings(request: Request, user: User) -> list[Booking]:
    now = utc_stamp(request.app.state.clock())
    return list_user_bookings(request.app.state.database, user.id, now)


@router.post("/bookings/{booking_id}/cancel")
def cancel(booking_id: ResourceId, request: Request, user: User) -> Booking:
    now = utc_stamp(request.app.state.clock())
    return cancel_booking(request.app.state.database, booking_id, user.id, now)
