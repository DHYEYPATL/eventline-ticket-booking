import sqlite3
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import AwareDatetime, BaseModel, Field, field_validator

from .auth import Admin, User
from .schemas import Input, ResourceId
from .store import connection

router = APIRouter(prefix="/api/events", tags=["events"])
Price = Annotated[Decimal, Field(ge=0, le=1_000_000, decimal_places=2)]
Text = Annotated[str, Field(min_length=1, max_length=120)]
EVENT_COLUMNS = "id, code, name, venue, category, starts_at, price_cents, seats_available"


class EventDetails(Input):
    code: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$")
    name: Text
    venue: Text
    category: Text
    starts_at: AwareDatetime
    ticket_price: Price

    @field_validator("code", "name", "venue", "category", mode="before")
    @classmethod
    def strip(cls, value):
        return value.strip() if isinstance(value, str) else value


class NewEvent(EventDetails):
    seats_available: int = Field(ge=0, le=1_000_000, strict=True)


class AddSeats(Input):
    seats: int = Field(ge=1, le=1_000_000, strict=True)


class Event(BaseModel):
    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    ticket_price: Decimal
    seats_available: int


class Filters(Input):
    name: str | None = Field(default=None, max_length=120)
    venue: str | None = Field(default=None, max_length=120)
    category: str | None = Field(default=None, max_length=120)
    date_from: AwareDatetime | None = None
    date_to: AwareDatetime | None = None
    min_price: Price | None = None
    max_price: Price | None = None


def utc_stamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="microseconds")


def cents(value: Decimal) -> int:
    return int(value * 100)


def money(value: int) -> Decimal:
    return Decimal(value).scaleb(-2)


def as_event(row: sqlite3.Row) -> Event:
    data = dict(row)
    return Event(**data, ticket_price=money(data.pop("price_cents")))


def event_fields(body: EventDetails) -> tuple:
    return (body.code.upper(), body.name, body.venue, body.category,
            utc_stamp(body.starts_at), cents(body.ticket_price))


def missing_event() -> HTTPException:
    return HTTPException(404, "Event not found.")


def duplicate_code(error: sqlite3.IntegrityError) -> HTTPException:
    if error.sqlite_errorcode != sqlite3.SQLITE_CONSTRAINT_UNIQUE:
        raise error
    return HTTPException(409, "That event code already exists.")


def upcoming(request: Request, filters: Filters) -> list[Event]:
    if (
        filters.date_from is not None and filters.date_to is not None
        and filters.date_from > filters.date_to
    ):
        raise HTTPException(422, "The start of the date range must not follow the end.")
    if (
        filters.min_price is not None and filters.max_price is not None
        and filters.min_price > filters.max_price
    ):
        raise HTTPException(422, "Minimum price cannot exceed maximum price.")
    constraints = ["archived = 0", "starts_at > ?"]
    values = [utc_stamp(request.app.state.clock())]
    for value, clause in [
        (filters.name, "instr(lower(name), lower(?)) > 0"),
        (filters.venue, "instr(lower(venue), lower(?)) > 0"),
        (filters.category, "lower(category) = lower(?)"),
    ]:
        if value and value.strip():
            constraints.append(clause)
            values.append(value.strip())
    for value, clause, convert in [
        (filters.date_from, "starts_at >= ?", utc_stamp),
        (filters.date_to, "starts_at <= ?", utc_stamp),
        (filters.min_price, "price_cents >= ?", cents),
        (filters.max_price, "price_cents <= ?", cents),
    ]:
        if value is not None:
            constraints.append(clause)
            values.append(convert(value))
    where = " AND ".join(constraints)
    with connection(request.app.state.database) as db:
        rows = db.execute(f"SELECT {EVENT_COLUMNS} FROM events WHERE {where} ORDER BY starts_at, id", values)
        return [as_event(row) for row in rows]


@router.get("")
def list_events(request: Request, user: User) -> list[Event]:
    return upcoming(request, Filters())


@router.get("/search")
def search_events(request: Request, user: User, filters: Annotated[Filters, Query()]) -> list[Event]:
    return upcoming(request, filters)


@router.get("/manage")
def manage_events(request: Request, admin: Admin) -> list[Event]:
    with connection(request.app.state.database) as db:
        rows = db.execute(
            f"SELECT {EVENT_COLUMNS} FROM events WHERE archived=0 ORDER BY starts_at DESC, id",
        )
        return [as_event(row) for row in rows]


@router.post("", status_code=201)
def create_event(body: NewEvent, request: Request, admin: Admin) -> Event:
    try:
        with connection(request.app.state.database, write=True) as db:
            row = db.execute(
                f"""INSERT INTO events (code, name, venue, category, starts_at, price_cents, seats_available)
                    VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING {EVENT_COLUMNS}""",
                (*event_fields(body), body.seats_available),
            ).fetchone()
    except sqlite3.IntegrityError as exc:
        raise duplicate_code(exc) from exc
    return as_event(row)


@router.put("/{event_id}")
def update_event(event_id: ResourceId, body: EventDetails, request: Request, admin: Admin) -> Event:
    try:
        with connection(request.app.state.database, write=True) as db:
            row = db.execute(
                f"""UPDATE events SET code=?, name=?, venue=?, category=?, starts_at=?, price_cents=?
                    WHERE id=? AND archived=0 RETURNING {EVENT_COLUMNS}""",
                (*event_fields(body), event_id),
            ).fetchone()
    except sqlite3.IntegrityError as exc:
        raise duplicate_code(exc) from exc
    if row is None:
        raise missing_event()
    return as_event(row)


@router.post("/{event_id}/add-seats")
def add_seats(event_id: ResourceId, body: AddSeats, request: Request, admin: Admin) -> Event:
    with connection(request.app.state.database, write=True) as db:
        row = db.execute(
            f"""UPDATE events SET seats_available = seats_available + ?
                WHERE id=? AND archived=0 RETURNING {EVENT_COLUMNS}""",
            (body.seats, event_id),
        ).fetchone()
    if row is None:
        raise missing_event()
    return as_event(row)


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: ResourceId, request: Request, admin: Admin) -> None:
    with connection(request.app.state.database, write=True) as db:
        found = db.execute("UPDATE events SET archived=1 WHERE id=? AND archived=0", (event_id,)).rowcount
    if not found:
        raise missing_event()
