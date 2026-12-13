from datetime import UTC, datetime
from decimal import Decimal

from fastapi import HTTPException


def utc_stamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="microseconds")


def cents(value: Decimal) -> int:
    return int(value * 100)


def money(value: int) -> Decimal:
    return Decimal(value).scaleb(-2)


def missing_event() -> HTTPException:
    return HTTPException(404, "Event not found.")
