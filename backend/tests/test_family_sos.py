"""Family SOS tests use local contacts and mocked messages only; no SMS is sent."""

import json
import os
import tempfile
import unittest
from urllib.parse import parse_qs
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services import family_sos


class FamilySOSApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {
            "MEDISENSE_DB_PATH": os.path.join(self.temp_dir.name, "test.sqlite3"),
            "TWILIO_ACCOUNT_SID": "", "TWILIO_AUTH_TOKEN": "",
            "TWILIO_FROM_NUMBER": "", "TWILIO_MESSAGING_SERVICE_SID": "",
        })
        self.env.start()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        self.env.stop()
        self.temp_dir.cleanup()

    def contact(self, **overrides):
        return {
            "name": "Synthetic Trusted Person",
            "phone_number": "+919876543210",
            "user_confirmed_trusted_contact": True,
            "consent_to_save": True,
            **overrides,
        }

    def create_contact(self, **overrides):
        return self.client.post("/api/family-sos/contacts", json=self.contact(**overrides)).json()

    def preview(self, contact_id, **overrides):
        return self.client.post("/api/family-sos/preview", json={
            "contact_id": contact_id,
            "sender_name": "Synthetic Sender",
            "share_location": False,
            "consent_to_share_location": False,
            "latitude": None,
            "longitude": None,
            **overrides,
        })

    def test_contact_requires_storage_consent_and_user_confirmation(self):
        self.assertEqual(self.client.post("/api/family-sos/contacts", json=self.contact(consent_to_save=False)).status_code, 400)
        self.assertEqual(self.client.post("/api/family-sos/contacts", json=self.contact(user_confirmed_trusted_contact=False)).status_code, 400)
        self.assertEqual(self.client.post("/api/family-sos/contacts", json=self.contact(phone_number="555-0100")).status_code, 422)
        self.assertEqual(self.client.get("/api/family-sos/contacts").json()["count"], 0)

    def test_contacts_are_listed_updated_and_deleted_without_duplicate_numbers(self):
        contact = self.create_contact()
        self.assertEqual(contact["user_confirmed_trusted_contact"], True)
        self.assertEqual(self.client.get("/api/family-sos/contacts").json()["count"], 1)
        duplicate = self.client.post("/api/family-sos/contacts", json=self.contact(name="Other synthetic person"))
        self.assertEqual(duplicate.status_code, 409)
        updated = self.client.put(f"/api/family-sos/contacts/{contact['contact_id']}", json=self.contact(name="Updated trusted person", phone_number="+919876543211"))
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["name"], "Updated trusted person")
        self.assertEqual(self.client.delete(f"/api/family-sos/contacts/{contact['contact_id']}").status_code, 204)
        self.assertEqual(self.client.get("/api/family-sos/contacts").json()["count"], 0)

    def test_preview_has_exact_recipient_and_message_and_demo_send_does_not_send(self):
        contact = self.create_contact()
        preview = self.preview(contact["contact_id"])
        self.assertEqual(preview.status_code, 200)
        data = preview.json()
        self.assertEqual(data["recipient_phone"], "+919876543210")
        self.assertEqual(data["mode"], "demo")
        self.assertIn("not an emergency dispatch", data["message_body"].lower())
        self.assertNotIn("Location:", data["message_body"])
        refused = self.client.post("/api/family-sos/alerts", json={"preview_id": data["preview_id"], "confirm_send": False})
        self.assertEqual(refused.status_code, 400)
        sent = self.client.post("/api/family-sos/alerts", json={"preview_id": data["preview_id"], "confirm_send": True})
        self.assertEqual(sent.status_code, 200)
        self.assertEqual(sent.json()["status"], "demo_not_sent")
        self.assertIsNone(sent.json()["message_id"])
        repeated = self.client.post("/api/family-sos/alerts", json={"preview_id": data["preview_id"], "confirm_send": True})
        self.assertEqual(repeated.status_code, 410)
        self.assertEqual(self.client.get("/api/family-sos/contacts").json()["count"], 1)

    def test_location_is_not_included_without_separate_consent(self):
        contact = self.create_contact()
        missing_consent = self.preview(contact["contact_id"], share_location=True, latitude=18.52, longitude=73.85)
        self.assertEqual(missing_consent.status_code, 422)
        consented = self.preview(
            contact["contact_id"], share_location=True, consent_to_share_location=True,
            latitude=18.52, longitude=73.85,
        )
        self.assertEqual(consented.status_code, 200)
        self.assertTrue(consented.json()["location_included"])
        self.assertIn("Location shared by Synthetic Sender: https://maps.google.com/?q=18.520000,73.850000", consented.json()["message_body"])
        coords_without_location_consent = self.preview(contact["contact_id"], latitude=18.52, longitude=73.85)
        self.assertEqual(coords_without_location_consent.status_code, 422)

    def test_deleted_or_changed_contact_invalidates_preview(self):
        contact = self.create_contact()
        preview = self.preview(contact["contact_id"]).json()
        self.client.delete(f"/api/family-sos/contacts/{contact['contact_id']}")
        response = self.client.post("/api/family-sos/alerts", json={"preview_id": preview["preview_id"], "confirm_send": True})
        self.assertEqual(response.status_code, 409)

    def test_emergency_registry_uses_official_india_112_source(self):
        response = self.client.get("/api/family-sos/emergency-contacts")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        contact = response.json()["contacts"][0]
        self.assertEqual(contact["number"], "112")
        self.assertIn("mha.gov.in", contact["source_url"])

    def test_twilio_send_uses_configured_backend_credentials_and_provider_status(self):
        contact = self.create_contact()
        env = {
            "TWILIO_ACCOUNT_SID": "testaccountsid",
            "TWILIO_AUTH_TOKEN": "synthetic-token",
            "TWILIO_FROM_NUMBER": "+14155550100",
            "TWILIO_MESSAGING_SERVICE_SID": "",
        }
        with patch.dict(os.environ, env), patch("app.services.family_sos.urlopen") as urlopen:
            preview = self.preview(contact["contact_id"]).json()
            urlopen.return_value.__enter__.return_value.read.return_value = json.dumps({"status": "queued", "sid": "SMsynthetic123"}).encode()
            response = self.client.post("/api/family-sos/alerts", json={"preview_id": preview["preview_id"], "confirm_send": True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "queued")
        self.assertEqual(response.json()["provider"], "twilio")
        request = urlopen.call_args.args[0]
        fields = parse_qs(request.data.decode())
        self.assertEqual(fields["To"], ["+919876543210"])
        self.assertEqual(fields["From"], ["+14155550100"])
        self.assertIn("MediSense Family SOS", fields["Body"][0])
        self.assertTrue(request.get_header("Authorization").startswith("Basic "))


if __name__ == "__main__":
    unittest.main()
