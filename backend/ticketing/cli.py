import argparse
import getpass
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .catalog import utc_stamp
from .store import connection, create_admin, initialize

DEMO_EVENTS = (
    ("AFTERHOURS-01", "After Hours Jazz", "The Courtyard", "Concert", 3, 19, 74900, 24),
    ("DESIGN-01", "Design & Future Forum", "Glasshouse Studio", "Conference", 5, 11, 115000, 38),
    ("COURT-01", "Sunday Court Club", "Northside Arena", "Sports", 7, 16, 39900, 16),
    ("STAGE-01", "Small Stage Stories", "Open Door Theatre", "Theatre", 9, 19, 55000, 0),
    ("PRINT-01", "Print Club: Make a Zine", "Paper Yard", "Workshop", 12, 14, 88000, 14),
)


IST = timezone(timedelta(hours=5, minutes=30))


def seed_demo(database: Path) -> int:
    today = datetime.now(IST).replace(minute=0, second=0, microsecond=0)
    with connection(database, write=True) as db:
        before = db.total_changes
        db.executemany(
            """INSERT INTO events (code, name, venue, category, starts_at, price_cents, seats_available)
               VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(code) DO NOTHING""",
            (
                (code, name, venue, category, utc_stamp((today + timedelta(days=days)).replace(hour=hour)),
                 price, seats)
                for code, name, venue, category, days, hour, price, seats in DEMO_EVENTS
            ),
        )
        return db.total_changes - before


def main():
    parser = argparse.ArgumentParser(description="Eventline local administration")
    parser.add_argument("--database", default=os.getenv("EVENTLINE_DB", "data/eventline.sqlite3"), type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("create-admin", help="Create an administrator; never elevates an existing user.")
    admin.add_argument("email")
    commands.add_parser("seed-demo", help="Add clearly fictional events to a scratch database.")
    args = parser.parse_args()
    initialize(args.database)
    if args.command == "seed-demo":
        print(f"Added {seed_demo(args.database)} sample events.")
        return
    password = getpass.getpass("Admin password (12–128 characters): ")
    if password != getpass.getpass("Repeat password: "):
        parser.exit(2, "Passwords did not match. No administrator was created.\n")
    try:
        create_admin(args.database, args.email, password)
    except sqlite3.IntegrityError:
        parser.exit(2, "That email already exists. Use a different email for the administrator.\n")
    except ValueError as error:
        parser.exit(2, f"{error}\n")
    print(f"Administrator created: {args.email}")


if __name__ == "__main__":
    main()
