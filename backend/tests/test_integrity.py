from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient

from tests.support import APICase
from ticketing.app import create_app


class IntegrityTests(APICase):
    def setUp(self):
        super().setUp()
        self.admin = self.headers("admin@example.test", admin=True)
        self.guest = self.headers()
        self.event = self.post_event(self.admin)
        self.path = f"/api/events/{self.event['id']}"

    def test_booking_and_session_persist_in_a_reopened_database(self):
        response = self.client.post(self.path + "/book", headers=self.guest, json={"tickets": 2})
        self.assertEqual(response.status_code, 201, response.text)

        with TestClient(create_app(self.database, clock=lambda: self.now)) as reopened:
            history = reopened.get("/api/bookings/me", headers=self.guest)
            catalog = reopened.get("/api/events", headers=self.guest)
        self.assertEqual(history.json(), [response.json()])
        self.assertEqual(catalog.json()[0]["seats_available"], 2)

    def test_concurrent_cancellation_restores_inventory_once(self):
        result = self.client.post(self.path + "/book", headers=self.guest, json={"tickets": 2})
        self.assertEqual(result.status_code, 201, result.text)
        cancel_path = f"/api/bookings/{result.json()['id']}/cancel"
        ready = Barrier(2, timeout=10)

        def cancel():
            ready.wait()
            return self.client.post(cancel_path, headers=self.guest).status_code

        with ThreadPoolExecutor(max_workers=2) as workers:
            first, second = workers.submit(cancel), workers.submit(cancel)
            self.assertEqual(sorted([first.result(), second.result()]), [200, 409])
        self.assertEqual(self.client.get("/api/events", headers=self.guest).json()[0]["seats_available"], 4)

    def test_out_of_range_resource_ids_return_validation_errors(self):
        for resource_id in (0, -1, 2**63):
            operations = (
                ("PUT", f"/api/events/{resource_id}", self.admin,
                 {key: value for key, value in self.event_payload().items() if key != "seats_available"}),
                ("DELETE", f"/api/events/{resource_id}", self.admin, None),
                ("POST", f"/api/events/{resource_id}/add-seats", self.admin, {"seats": 1}),
                ("POST", f"/api/events/{resource_id}/book", self.guest, {"tickets": 1}),
                ("POST", f"/api/bookings/{resource_id}/cancel", self.guest, None),
            )
            for method, path, headers, body in operations:
                with self.subTest(method=method, path=path):
                    with TestClient(self.app, raise_server_exceptions=False) as client:
                        result = client.request(method, path, headers=headers, json=body)
                    self.assertEqual(result.status_code, 422, result.text)
