"""Google Places adapter tests; responses are synthetic and no live search is made."""

import json
import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services import doctors


class DoctorFinderAdapterTests(unittest.TestCase):
    @patch("app.services.doctors.urlopen")
    def test_uses_backend_key_minimal_field_mask_and_returns_timestamped_listings(self, urlopen):
        payload = {
            "places": [{
                "id": "test-place-1",
                "displayName": {"text": "Synthetic Clinic"},
                "formattedAddress": "Synthetic area address",
                "primaryTypeDisplayName": {"text": "Doctor"},
                "nationalPhoneNumber": "+91 00000 00000",
                "googleMapsUri": "https://www.google.com/maps/place/Synthetic+Clinic",
            }],
        }
        urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(payload).encode()
        result = doctors.search_places(
            query="family doctor", location_text=None, latitude=18.52, longitude=73.85, api_key="server-only-test-key"
        )
        request = urlopen.call_args.args[0]
        body = json.loads(request.data)
        self.assertEqual(request.full_url, "https://places.googleapis.com/v1/places:searchText")
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.get_header("X-goog-api-key"), "server-only-test-key")
        self.assertNotIn("*", request.get_header("X-goog-fieldmask"))
        self.assertEqual(body["textQuery"], "family doctor")
        self.assertEqual(body["maxResultCount"], 10)
        self.assertEqual(body["locationBias"]["circle"]["center"], {"latitude": 18.52, "longitude": 73.85})
        self.assertEqual(result["results"][0]["provider_name"], "Synthetic Clinic")
        self.assertEqual(result["results"][0]["specialty"], "Doctor")
        self.assertTrue(result["checked_at"].endswith("Z"))
        self.assertIn("Google Maps Platform Places API", result["provider"])
        self.assertIn("not stored", " ".join(result["limitations"]))

    @patch("app.services.doctors.urlopen")
    def test_manual_area_text_is_combined_with_query_and_empty_places_are_honest(self, urlopen):
        urlopen.return_value.__enter__.return_value.read.return_value = b'{"places": []}'
        result = doctors.search_places(query="clinic", location_text="Pune", latitude=None, longitude=None, api_key="key")
        body = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(body["textQuery"], "clinic near Pune")
        self.assertNotIn("locationBias", body)
        self.assertEqual(result["status"], "no_results")
        self.assertEqual(result["results"], [])

    def test_missing_key_uses_manual_fallback(self):
        with patch.dict(os.environ, {"GOOGLE_MAPS_API_KEY": ""}):
            self.assertFalse(doctors.configured())
            with self.assertRaises(doctors.PlacesUnavailable):
                doctors.search_places(query="doctor", location_text="Pune", latitude=None, longitude=None)


class DoctorFinderApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {
            "MEDISENSE_DB_PATH": os.path.join(self.temp_dir.name, "test.sqlite3"),
            "GOOGLE_MAPS_API_KEY": "",
        })
        self.env.start()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        self.env.stop()
        self.temp_dir.cleanup()

    def test_status_does_not_expose_key_and_missing_provider_has_fallback(self):
        status = self.client.get("/api/doctors/provider")
        self.assertEqual(status.status_code, 200)
        self.assertFalse(status.json()["provider_configured"])
        self.assertNotIn("key", status.text.lower())
        missing = self.client.post("/api/doctors/search", json={
            "query": "doctor", "location_text": "Pune", "consent_to_send": True,
        })
        self.assertEqual(missing.status_code, 503)

    @patch("app.api.doctors.search_places")
    def test_search_requires_external_consent_and_returns_nostore_provider_data(self, search_places):
        os.environ["GOOGLE_MAPS_API_KEY"] = "server-only-test-key"
        denied = self.client.post("/api/doctors/search", json={
            "query": "doctor", "location_text": "Pune", "consent_to_send": False,
        })
        self.assertEqual(denied.status_code, 400)
        search_places.return_value = {
            "status": "results", "provider": doctors.PROVIDER_NAME, "checked_at": "2026-12-04T00:00:00Z",
            "results": [{
                "place_id": "test-id", "provider_name": "Synthetic Clinic", "address": "Pune",
                "specialty": "Doctor", "phone": None, "maps_url": "https://www.google.com/maps/place/test-id",
            }], "limitations": ["Call to verify."],
        }
        response = self.client.post("/api/doctors/search", json={
            "query": "doctor", "location_text": "Pune", "consent_to_send": True,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(response.json()["results"][0]["provider_name"], "Synthetic Clinic")
        search_places.assert_called_once()
        self.assertNotIn("Synthetic Clinic", self.client.get("/api/doctors/provider").text)

    @patch("app.api.doctors.search_places", side_effect=doctors.PlacesUnavailable("provider timeout"))
    def test_provider_failure_is_reported_without_fabricated_results(self, search_places):
        os.environ["GOOGLE_MAPS_API_KEY"] = "server-only-test-key"
        response = self.client.post("/api/doctors/search", json={
            "query": "doctor", "location_text": "Pune", "consent_to_send": True,
        })
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"], "provider timeout")
        search_places.assert_called_once()

    def test_invalid_or_ambiguous_location_request_is_rejected(self):
        cases = [
            {"query": "doctor", "location_text": " ", "consent_to_send": True},
            {"query": "doctor", "location_text": None, "latitude": 18.52, "consent_to_send": True},
            {"query": "doctor", "location_text": None, "latitude": 91, "longitude": 20, "consent_to_send": True},
            {"query": "x", "location_text": "Pune", "consent_to_send": True},
        ]
        for body in cases:
            with self.subTest(body=body):
                self.assertEqual(self.client.post("/api/doctors/search", json=body).status_code, 422)


if __name__ == "__main__":
    unittest.main()
