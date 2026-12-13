from datetime import datetime, timedelta, timezone

from ticketing.cli import seed_demo
from tests.support import APICase


class PolishTests(APICase):
    def test_capacity_error_uses_singular_for_one_seat(self):
        admin = self.headers("admin@example.test", admin=True)
        event = self.post_event(admin, seats_available=1)
        result = self.client.post(f"/api/events/{event['id']}/book", headers=admin, json={"tickets": 2})
        self.assertEqual(result.json()["detail"], "Only 1 seat is available.")

    def test_demo_events_start_at_sensible_indian_hours(self):
        seed_demo(self.database)
        self.now = datetime(2020, 1, 1, tzinfo=timezone.utc)  # keeps demo events upcoming
        ist = timezone(timedelta(hours=5, minutes=30))
        for event in self.client.get("/api/events", headers=self.headers()).json():
            hour = datetime.fromisoformat(event["starts_at"]).astimezone(ist).hour
            self.assertTrue(9 <= hour <= 21, (event["code"], hour))
