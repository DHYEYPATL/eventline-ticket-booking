import sqlite3
from contextlib import closing
from datetime import timedelta

from tests.support import APICase


class AuthenticationTests(APICase):
    def test_register_and_login_normalize_email_and_never_return_password(self):
        account = self.register(" Guest@Example.Test ")
        self.assertEqual(account.status_code, 201, account.text)
        self.assertEqual(account.json(), {"id": 1, "email": "guest@example.test", "role": "user"})
        result = self.login("GUEST@EXAMPLE.TEST")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["token_type"], "bearer")
        self.assertTrue(result.json()["access_token"])

    def test_duplicate_and_invalid_credentials(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.register("GUEST@example.test").status_code, 409)
        self.assertEqual(self.login(password="not-the-password").status_code, 401)
        self.assertEqual(self.login("absent@example.test").status_code, 401)

    def test_password_and_bearer_token_are_not_stored_in_plaintext(self):
        self.register()
        raw = self.login().json()["access_token"]
        with closing(sqlite3.connect(self.database)) as db:
            stored_password, = db.execute("SELECT password_hash FROM users").fetchone()
            stored_token, = db.execute("SELECT token_hash FROM sessions").fetchone()
        self.assertNotIn("long-test-password", stored_password)
        self.assertNotEqual(raw, stored_token)

    def test_token_expires_and_register_cannot_set_role(self):
        self.assertEqual(self.register(role="admin").status_code, 422)
        headers = self.headers()
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).json()["role"], "user")
        self.now += timedelta(hours=12)
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)

    def test_logout_revokes_the_token(self):
        headers = self.headers()
        self.assertEqual(self.client.post("/api/auth/logout", headers=headers).status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)

    def test_invalid_bearer_tokens_are_rejected(self):
        self.register()
        invalid_headers = [
            {"Authorization": "Bearer not-a-real-token"},
            {"Authorization": "Basic not-a-real-token"},
        ]
        for headers in invalid_headers:
            with self.subTest(authorization=headers["Authorization"]):
                response = self.client.get("/api/auth/me", headers=headers)
                self.assertEqual(response.status_code, 401, response.text)
