import sqlite3
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from fastapi import HTTPException
from pydantic import BaseModel

from .common import missing_event, money
from .store import connection

BOOKINGS_VIEW = """
    SELECT b.id, b.user_id, b.event_id, b.tickets, b.unit_price_cents, b.total_cents,
           b.booked_at, b.status, e.name AS event_name, e.venue AS event_venue,
           e.starts_at AS event_starts_at, e.archived AS event_archived
    FROM bookings b JOIN events e ON b.event_id = e.id
"""


class Booking(BaseModel):
    id: int
    user_id: int
    event_id: int
    event_name: str
    event_venue: str
    event_starts_at: datetime
    event_archived: bool
    tickets: int
    unit_price: Decimal
    total_price: Decimal
    booked_at: datetime
    status: str
    can_cancel: bool


def as_booking(row: sqlite3.Row, now: str) -> Booking:
    values = dict(row)
    values["unit_price"] = money(values.pop("unit_price_cents"))
    values["total_price"] = money(values.pop("total_cents"))
    values["can_cancel"] = values["status"] == "confirmed" and values["event_starts_at"] > now
    return Booking(**values)


def select_booking(db: sqlite3.Connection, booking_id: int, user_id: int):
    return db.execute(BOOKINGS_VIEW + " WHERE b.id = ? AND b.user_id = ?", (booking_id, user_id)).fetchone()


def reserve_tickets(database: Path, event_id: int, user_id: int, tickets: int, now: str) -> Booking:
    with connection(database, write=True) as db:
        event = db.execute(
            "SELECT price_cents, starts_at, seats_available FROM events WHERE id=? AND archived=0",
            (event_id,),
        ).fetchone()
        if event is None:
            raise missing_event()
        if event["starts_at"] <= now:
            raise HTTPException(409, "This event has already started.")
        if tickets > event["seats_available"]:
            left = event["seats_available"]
            noun = "seat is" if left == 1 else "seats are"
            raise HTTPException(409, f"Only {left} {noun} available.")
        db.execute("UPDATE events SET seats_available = seats_available - ? WHERE id=?", (tickets, event_id))
        booking_id = db.execute(
            """INSERT INTO bookings (user_id, event_id, tickets, unit_price_cents, total_cents, booked_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, event_id, tickets, event["price_cents"], tickets * event["price_cents"], now),
        ).lastrowid
        return as_booking(select_booking(db, booking_id, user_id), now)


def list_user_bookings(database: Path, user_id: int, now: str) -> list[Booking]:
    with connection(database) as db:
        rows = db.execute(BOOKINGS_VIEW + " WHERE b.user_id = ? ORDER BY b.booked_at DESC, b.id DESC", (user_id,))
        return [as_booking(row, now) for row in rows]


def cancel_booking(database: Path, booking_id: int, user_id: int, now: str) -> Booking:
    with connection(database, write=True) as db:
        booking = select_booking(db, booking_id, user_id)
        if booking is None:
            raise HTTPException(404, "Booking not found.")
        if booking["status"] == "cancelled":
            raise HTTPException(409, "This booking was already cancelled.")
        if booking["event_starts_at"] <= now:
            raise HTTPException(409, "Bookings can only be cancelled before the event starts.")
        db.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (booking_id,))
        db.execute(
            "UPDATE events SET seats_available = seats_available + ? WHERE id=?",
            (booking["tickets"], booking["event_id"]),
        )
        return as_booking(select_booking(db, booking_id, user_id), now)
