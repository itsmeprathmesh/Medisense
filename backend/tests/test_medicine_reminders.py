"""API tests for explicitly confirmed local reminder schedules."""

import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


class MedicineReminderApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"MEDISENSE_DB_PATH": os.path.join(self.temp_dir.name, "test.sqlite3")})
        self.env.start()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        self.env.stop()
        self.temp_dir.cleanup()

    def schedule(self, **overrides):
        return {
            "medicine_name": "User label A",
            "instructions": "As entered by the user",
            "times": ["08:00", "20:00"],
            "start_date": "2026-12-04",
            "end_date": "2026-12-10",
            "timezone_name": "Asia/Kolkata",
            "enabled": True,
            "user_confirmed_schedule": True,
            "consent_to_save": True,
            **overrides,
        }

    def test_schedule_requires_confirmation_and_local_storage_consent(self):
        refused = self.client.post("/api/medicine-reminders", json=self.schedule(consent_to_save=False))
        self.assertEqual(refused.status_code, 400)
        unconfirmed = self.client.post("/api/medicine-reminders", json=self.schedule(user_confirmed_schedule=False))
        self.assertEqual(unconfirmed.status_code, 400)
        self.assertEqual(self.client.get("/api/medicine-reminders").json()["count"], 0)

    def test_browser_update_preflight_is_allowed_for_configured_local_origin(self):
        response = self.client.options(
            "/api/medicine-reminders/example",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "PUT",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("PUT", response.headers["access-control-allow-methods"])

    def test_valid_schedule_can_be_read_updated_disabled_and_deleted(self):
        response = self.client.post("/api/medicine-reminders", json=self.schedule())
        self.assertEqual(response.status_code, 201)
        created = response.json()
        self.assertEqual(created["times"], ["08:00", "20:00"])
        self.assertNotIn("user_confirmed_schedule", created)
        self.assertEqual(self.client.get(f"/api/medicine-reminders/{created['reminder_id']}").status_code, 200)
        listed = self.client.get("/api/medicine-reminders").json()
        self.assertEqual(listed["count"], 1)
        updated = self.client.put(
            f"/api/medicine-reminders/{created['reminder_id']}",
            json=self.schedule(times=["09:15"], enabled=False, end_date=None),
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["times"], ["09:15"])
        self.assertFalse(updated.json()["enabled"])
        self.assertIsNone(updated.json()["end_date"])
        self.assertEqual(self.client.delete(f"/api/medicine-reminders/{created['reminder_id']}").status_code, 204)
        self.assertEqual(self.client.get("/api/medicine-reminders").json()["count"], 0)

    def test_rejects_invalid_time_timezone_dates_and_extra_fields(self):
        cases = [
            self.schedule(times=["24:00"]),
            self.schedule(times=["08:00", "08:00"]),
            self.schedule(timezone_name="Moon/Base"),
            self.schedule(start_date="2026-12-11", end_date="2026-12-10"),
            self.schedule(inferred_dose="1 tablet"),
        ]
        for request in cases:
            with self.subTest(request=request):
                self.assertEqual(self.client.post("/api/medicine-reminders", json=request).status_code, 422)
        self.assertEqual(self.client.get("/api/medicine-reminders").json()["count"], 0)

    def test_user_schedule_values_are_preserved_without_inference(self):
        text = "User-entered instructions; do not reinterpret"
        response = self.client.post("/api/medicine-reminders", json=self.schedule(instructions=text))
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["instructions"], text)
        self.assertEqual(self.client.get("/api/medicine-reminders").json()["reminders"][0]["instructions"], text)


if __name__ == "__main__":
    unittest.main()
