from datetime import timedelta

from tests.support import APICase


class EventTests(APICase):
    def setUp(self):
        super().setUp()
        self.admin = self.headers("admin@example.test", admin=True)
        self.guest = self.headers()

    def test_listing_requires_a_session_and_admin_only_operations_are_protected(self):
        event = self.post_event(self.admin)
        path = f"/api/events/{event['id']}"
        self.assertEqual(self.client.get("/api/events").status_code, 401)
        self.assertEqual(self.client.get("/api/events/search").status_code, 401)
        results = [
            self.client.post("/api/events", headers=self.guest, json=self.event_payload()),
            self.client.put(path, headers=self.guest, json=self.event_payload()),
            self.client.delete(path, headers=self.guest),
            self.client.post(path + "/add-seats", headers=self.guest, json={"seats": 2}),
        ]
        self.assertEqual([r.status_code for r in results], [403] * 4)

    def test_uniqueness_on_create_and_update_is_case_insensitive(self):
        first = self.post_event(self.admin)
        second = self.post_event(self.admin, code="JAZZ-02")
        payload = self.event_payload(code=" jazz-01 ")
        result = self.client.post("/api/events", headers=self.admin, json=payload)
        self.assertEqual(result.status_code, 409)
        del payload["seats_available"]
        result = self.client.put(f"/api/events/{second['id']}", headers=self.admin, json=payload)
        self.assertEqual(result.status_code, 409)
        self.assertIn("code", result.json()["detail"].lower())
        self.assertNotEqual(first["id"], second["id"])

    def test_upcoming_only_and_search_combines_all_filters(self):
        first = self.post_event(self.admin)
        self.post_event(self.admin, code="PAST", starts_at=(self.now - timedelta(hours=1)).isoformat())
        self.post_event(self.admin, code="OTHER", name="Sports Week", category="Sports", ticket_price="495")
        self.post_event(self.admin, code="OTHER-2", venue="Harbor Hall")
        upcoming = self.client.get("/api/events", headers=self.guest).json()
        self.assertEqual(len(upcoming), 3)
        result = self.client.get("/api/events/search", headers=self.guest, params={
            "name": "jaZZ", "venue": "old", "category": "concert",
            "date_from": "2027-01-08T00:00:00Z", "date_to": "2027-01-09T00:00:00Z",
            "min_price": "240.00", "max_price": "249.50",
        })
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual([event["id"] for event in result.json()], [first["id"]])

    def test_search_rejects_reversed_or_naive_ranges(self):
        for params in ({"min_price": "25", "max_price": "10"},
                       {"date_from": "2027-01-10T00:00:00Z", "date_to": "2027-01-09T00:00:00Z"},
                       {"date_from": "2027-01-01T12:30:00"},
                       {"min_price": "-1"}):
            with self.subTest(params=params):
                response = self.client.get("/api/events/search", headers=self.guest, params=params)
                self.assertEqual(response.status_code, 422)

    def test_update_add_seats_and_archive(self):
        event = self.post_event(self.admin)
        path = f"/api/events/{event['id']}"
        new = self.event_payload(name="Jazz at Midnight", ticket_price="499")
        new.pop("seats_available")
        updated = self.client.put(path, headers=self.admin, json=new)
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["name"], "Jazz at Midnight")
        invalid = self.client.post(path + "/add-seats", headers=self.admin, json={"seats": True})
        self.assertEqual(invalid.status_code, 422)
        added = self.client.post(path + "/add-seats", headers=self.admin, json={"seats": 50})
        self.assertEqual(added.json()["seats_available"], 54)
        self.assertEqual(self.client.delete(path, headers=self.admin).status_code, 204)
        self.assertEqual(self.client.get("/api/events", headers=self.guest).json(), [])
        self.assertEqual(self.client.delete(path, headers=self.admin).status_code, 404)

    def test_rejects_naive_event_time_fractional_inventory_and_subcent_price(self):
        for bad in ({"starts_at": "2027-01-08T00:00:00"}, {"seats_available": 2.5},
                    {"ticket_price": "12.005"}, {"code": "x y"}, {"name": "  "}):
            with self.subTest(bad=bad):
                result = self.client.post("/api/events", headers=self.admin, json=self.event_payload(**bad))
                self.assertEqual(result.status_code, 422, result.text)

    def test_admin_management_includes_past_but_not_archived_events(self):
        past = self.post_event(self.admin, starts_at=(self.now - timedelta(days=1)).isoformat())
        archived = self.post_event(self.admin, code="ARCHIVED")
        self.client.delete(f"/api/events/{archived['id']}", headers=self.admin)
        result = self.client.get("/api/events/manage", headers=self.admin)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual([item["id"] for item in result.json()], [past["id"]])
        self.assertEqual(self.client.get("/api/events/manage", headers=self.guest).status_code, 403)

    def test_edit_cannot_change_inventory(self):
        event = self.post_event(self.admin)
        result = self.client.put(f"/api/events/{event['id']}", headers=self.admin,
                                 json=self.event_payload(seats_available=20))
        self.assertEqual(result.status_code, 422)
        self.assertEqual(self.client.get("/api/events", headers=self.guest).json()[0]["seats_available"], 4)

    def test_add_seats_rejects_invalid_quantities_without_changing_inventory(self):
        event = self.post_event(self.admin)
        path = f"/api/events/{event['id']}/add-seats"
        invalid_quantities = [0, -1, 1.5, 1.0, "2", True, None]
        for quantity in invalid_quantities:
            with self.subTest(quantity=quantity):
                response = self.client.post(path, headers=self.admin, json={"seats": quantity})
                self.assertEqual(response.status_code, 422, response.text)
        current_events = self.client.get("/api/events", headers=self.guest).json()
        current_event = next(item for item in current_events if item["id"] == event["id"])
        self.assertEqual(current_event["seats_available"], 4)
