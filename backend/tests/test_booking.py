from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from tests.support import APICase


class BookingTests(APICase):
    def setUp(self):
        super().setUp()
        self.admin = self.headers("admin@example.test", admin=True)
        self.guest = self.headers()
        self.event = self.post_event(self.admin)
        self.path = f"/api/events/{self.event['id']}"

    def book(self, tickets, headers=None, path=None):
        return self.client.post((path or self.path) + "/book",
                                headers=self.guest if headers is None else headers, json={"tickets": tickets})

    def seats(self):
        return next(item["seats_available"] for item in
                    self.client.get("/api/events", headers=self.guest).json() if item["id"] == self.event["id"])

    def test_booking_records_quantity_price_timestamp_and_decrements_inventory(self):
        result = self.book(2)
        self.assertEqual(result.status_code, 201, result.text)
        booking = result.json()
        self.assertEqual(booking["event_id"], self.event["id"])
        self.assertEqual(booking["tickets"], 2)
        self.assertEqual(booking["total_price"], "499.00")
        self.assertEqual(booking["status"], "confirmed")
        self.assertEqual(booking["booked_at"], "2027-01-01T12:00:00Z")
        self.assertEqual(self.seats(), 2)
        current = self.client.get("/api/bookings/me", headers=self.guest)
        self.assertEqual(current.json(), [booking])

    def test_invalid_amounts_and_insufficient_capacity_do_not_change_stock(self):
        for quantity in (0, -1, 1.5, 1.0, "2", True, None):
            with self.subTest(quantity=quantity):
                response = self.book(quantity)
                self.assertEqual(response.status_code, 422)
        self.assertEqual(self.book(5).status_code, 409)
        self.assertEqual(self.seats(), 4)
        self.assertEqual(self.client.get("/api/bookings/me", headers=self.guest).json(), [])

    def test_bookings_require_authentication(self):
        self.assertEqual(self.book(1, {}).status_code, 401)
        self.assertEqual(self.client.get("/api/bookings/me").status_code, 401)
        self.assertEqual(self.client.post("/api/bookings/1/cancel").status_code, 401)

    def test_event_at_start_time_cannot_be_booked_or_cancelled(self):
        booking = self.book(1).json()
        self.now += timedelta(days=7)
        self.guest = self.headers()  # Renew the session so this tests the event rule.
        self.assertEqual(self.book(1).status_code, 409)
        response = self.client.post(f"/api/bookings/{booking['id']}/cancel", headers=self.guest)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.client.get("/api/bookings/me", headers=self.guest).json()[0]["status"], "confirmed")

    def test_only_owner_can_cancel_once_and_stock_is_restored(self):
        booking = self.book(3).json()
        path = f"/api/bookings/{booking['id']}/cancel"
        other = self.headers("other@example.test")
        self.assertEqual(self.client.get("/api/bookings/me", headers=other).json(), [])
        self.assertEqual(self.client.post(path, headers=other).status_code, 404)
        self.assertEqual(self.client.post(path, headers=self.admin).status_code, 404)
        self.assertEqual(self.seats(), 1)
        result = self.client.post(path, headers=self.guest)
        self.assertEqual(result.json()["status"], "cancelled")
        self.assertEqual(self.seats(), 4)
        self.assertEqual(self.client.post(path, headers=self.guest).status_code, 409)
        self.assertEqual(self.seats(), 4)

    def test_simultaneous_bookings_cannot_oversell(self):
        other = self.headers("other@example.test")
        ready = Barrier(2, timeout=10)

        def compete(headers):
            ready.wait()
            return self.book(3, headers).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(compete, [self.guest, other]))
        self.assertEqual(sorted(statuses), [201, 409])
        self.assertEqual(self.seats(), 1)

    def test_booking_history_preserves_price_and_survives_event_archive(self):
        booking = self.book(2).json()
        update = self.event_payload(ticket_price="800.00")
        del update["seats_available"]
        self.assertEqual(self.client.put(self.path, headers=self.admin, json=update).status_code, 200)
        self.assertEqual(self.client.delete(self.path, headers=self.admin).status_code, 204)
        self.assertEqual(self.book(1).status_code, 404)
        history = self.client.get("/api/bookings/me", headers=self.guest).json()
        self.assertEqual(history[0]["total_price"], "499.00")
        self.assertTrue(history[0]["event_archived"])
        self.assertEqual(self.client.post(f"/api/bookings/{booking['id']}/cancel",
                                          headers=self.guest).status_code, 200)
