from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from fastapi.testclient import TestClient

from ticketing.app import create_app
from ticketing.store import create_admin


class APICase(TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.database = Path(directory) / "test.sqlite3"
        self.now = datetime(2027, 1, 1, 12, tzinfo=UTC)
        self.app = create_app(self.database, clock=lambda: self.now)
        self.client = self.enterContext(TestClient(self.app))

    def register(self, email="guest@example.test", **extra):
        return self.client.post("/api/auth/register", json={
            "email": email, "password": "long-test-password", **extra,
        })

    def login(self, email="guest@example.test", password="long-test-password"):
        return self.client.post("/api/auth/login", json={"email": email, "password": password})

    def headers(self, email="guest@example.test", *, admin=False):
        if admin:
            create_admin(self.database, email, "long-test-password")
        else:
            self.register(email)
        response = self.login(email)
        self.assertEqual(response.status_code, 200, response.text)
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    def event_payload(self, **extra):
        return {
            "code": "JAZZ-01", "name": "Jazz After Dark", "venue": "Old Mill",
            "category": "Concert", "starts_at": (self.now + timedelta(days=7)).isoformat(),
            "ticket_price": "249.50", "seats_available": 4, **extra,
        }

    def post_event(self, headers, **extra):
        result = self.client.post("/api/events", headers=headers, json=self.event_payload(**extra))
        self.assertEqual(result.status_code, 201, result.text)
        return result.json()
