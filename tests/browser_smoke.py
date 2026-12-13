"""Exercise the built application against real SQLite and capture documentation screenshots."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DIST = ROOT / "frontend" / "dist"
PASSWORD = "test-only-passphrase"


def free_port():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        return server.getsockname()[1]


def prepare(database):
    script = """
from pathlib import Path
from os import environ
from ticketing.cli import seed_demo
from ticketing.store import create_admin, initialize

database = Path(environ["EVENTLINE_DB"])
initialize(database)
seed_demo(database)
create_admin(database, "organizer@example.test", environ["SMOKE_ADMIN_PASSWORD"])
"""
    subprocess.run([sys.executable, "-c", script], cwd=BACKEND,
                   env={**os.environ, "EVENTLINE_DB": str(database), "SMOKE_ADMIN_PASSWORD": PASSWORD}, check=True)


def wait_for_server(base, process):
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("Eventline server exited before startup.")
        try:
            with urlopen(base + "/api/health", timeout=1) as result:
                if result.status == 200:
                    return
        except URLError:
            time.sleep(0.1)
    raise RuntimeError("Eventline did not become ready.")


def login(page, email):
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_label("Password", exact=True).fill(PASSWORD)
    page.get_by_role("button", name="Sign in", exact=True).click()
    expect(page.get_by_role("heading", name="Upcoming events.")).to_be_visible()


def visitor_journey(browser, base, screenshots):
    desktop = browser.new_page(viewport={"width": 1400, "height": 1050}, timezone_id="Asia/Kolkata")
    errors = []
    desktop.on("pageerror", lambda error: errors.append(str(error)))
    desktop.on("dialog", lambda dialog: dialog.accept())
    desktop.goto(base)
    expect(desktop.get_by_role("heading", name="Sign in")).to_be_visible()
    desktop.screenshot(path=screenshots / "sign-in.png", full_page=True)
    desktop.get_by_role("button", name="Create an account", exact=True).click()
    desktop.get_by_label("Email", exact=True).fill("guest@example.test")
    desktop.get_by_label("Password", exact=True).fill(PASSWORD)
    desktop.get_by_role("button", name="Create account", exact=True).click()
    expect(desktop.get_by_text("Account created. You can sign in now.")).to_be_visible()
    login(desktop, "guest@example.test")
    expect(desktop.get_by_role("article")).to_have_count(5)
    expect(desktop.get_by_role("button", name="Sold out")).to_be_disabled()
    expect(desktop.get_by_role("button", name="Sold out")).to_have_css("background-color", "rgb(235, 230, 229)")
    desktop.screenshot(path=screenshots / "explore.png", full_page=True)

    desktop.get_by_label("Event name").fill("jazz")
    desktop.get_by_role("button", name="Search events").click()
    expect(desktop.get_by_role("heading", name="Search results.")).to_be_visible()
    expect(desktop.get_by_role("article")).to_have_count(1)
    desktop.get_by_role("button", name="Book", exact=True).click()
    desktop.get_by_label("Tickets", exact=True).fill("2")
    desktop.get_by_role("button", name="Confirm booking").click()
    expect(desktop.get_by_text("23 seats left")).to_have_count(0)
    expect(desktop.get_by_text("22 seats left")).to_be_visible()
    desktop.get_by_role("button", name="My bookings", exact=True).click()
    expect(desktop.get_by_text("confirmed", exact=True)).to_be_visible()
    expect(desktop.get_by_text("₹1,498.00", exact=True)).to_be_visible()
    desktop.screenshot(path=screenshots / "my-bookings.png", full_page=True)
    desktop.get_by_role("button", name="Cancel booking").click()
    expect(desktop.get_by_text("cancelled", exact=True)).to_be_visible()
    desktop.get_by_role("button", name="Explore").click()
    expect(desktop.get_by_text("24 seats left")).to_be_visible()
    desktop.reload()
    expect(desktop.get_by_role("heading", name="Upcoming events.")).to_be_visible()
    desktop.get_by_role("button", name="Sign out").click()
    expect(desktop.get_by_role("heading", name="Sign in")).to_be_visible()
    assert not errors, errors
    desktop.close()


def organizer_journey(browser, base, screenshots):
    mobile = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True,
                              device_scale_factor=1, has_touch=True, timezone_id="Asia/Kolkata")
    mobile.on("dialog", lambda dialog: dialog.accept())
    mobile.goto(base)
    login(mobile, "organizer@example.test")
    expect(mobile.get_by_role("article")).to_have_count(5)
    assert mobile.evaluate("document.documentElement.scrollWidth === innerWidth"), "Mobile page overflows"
    mobile.screenshot(path=screenshots / "mobile-explore.png", full_page=True)
    mobile.get_by_role("button", name="Admin", exact=True).click()
    expect(mobile.get_by_role("heading", name="Manage events.")).to_be_visible()
    assert mobile.evaluate(
        "document.documentElement.scrollWidth === window.innerWidth"
    ), "Mobile admin dashboard has horizontal overflow"
    mobile.get_by_role("button", name="New event").click()
    fields = {
        "Event code": "SMOKE-01", "Event name": "Smoke Test Live", "Venue": "Garden Hall",
        "Category": "Workshop", "Local date and time": "2030-08-12T18:00",
        "Ticket price (₹)": "475.50", "Initial seats": "4",
    }
    for label, value in fields.items():
        mobile.get_by_label(label, exact=True).fill(value)
    mobile.get_by_role("button", name="Create event", exact=True).click()
    event = mobile.get_by_role("article").filter(has_text="SMOKE-01")
    expect(event).to_be_visible()
    event.get_by_role("button", name="Edit", exact=True).click()
    mobile.get_by_label("Event name", exact=True).fill("Smoke Test Workshop")
    mobile.get_by_role("button", name="Save changes").click()
    expect(event.get_by_role("heading", name="Smoke Test Workshop")).to_be_visible()
    event.get_by_role("button", name="Add seats").click()
    mobile.get_by_label("Seats to add").fill("3")
    mobile.get_by_role("button", name="Save seats").click()
    expect(event.get_by_text("7 available")).to_be_visible()
    event.get_by_role("button", name="Delete").click()
    expect(event).to_have_count(0)
    expect(mobile.get_by_text("Event archived.", exact=True)).to_be_visible()
    mobile.close()

    desktop = browser.new_page(viewport={"width": 1400, "height": 1050}, timezone_id="Asia/Kolkata")
    desktop.goto(base)
    login(desktop, "organizer@example.test")
    desktop.get_by_role("button", name="Admin", exact=True).click()
    expect(desktop.get_by_role("article")).to_have_count(5)
    desktop.screenshot(path=screenshots / "admin.png", full_page=True)
    desktop.close()


def main():
    if not (DIST / "index.html").is_file():
        raise SystemExit("Build the frontend with npm run build before running the browser smoke test.")
    screenshots = Path(os.environ.get("SCREENSHOT_DIR", ROOT / "docs" / "screenshots"))
    screenshots.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        database = Path(tmp) / "browser.sqlite3"
        prepare(database)
        port = free_port()
        base = f"http://127.0.0.1:{port}"
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "ticketing.app:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=BACKEND,
            env={**os.environ, "EVENTLINE_DB": str(database), "EVENTLINE_FRONTEND": str(DIST)},
        )
        try:
            wait_for_server(base, process)
            with sync_playwright() as playwright:
                executable = os.environ.get("CHROMIUM_EXECUTABLE")
                browser = playwright.chromium.launch(**({"executable_path": executable} if executable else {}))
                visitor_journey(browser, base, screenshots)
                print("PASS: desktop attendee registers, searches, books, reloads and cancels", flush=True)
                organizer_journey(browser, base, screenshots)
                print("PASS: mobile organizer creates, edits, changes inventory and archives", flush=True)
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=20)


if __name__ == "__main__":
    main()
