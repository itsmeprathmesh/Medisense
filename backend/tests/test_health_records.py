"""Consent, file validation, private storage, viewing, and deletion tests."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import db
from app.main import app
from app.services import health_records


class HealthRecordApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {
            "MEDISENSE_DB_PATH": os.path.join(self.temp_dir.name, "test.sqlite3"),
            "MEDISENSE_RECORDS_DIR": os.path.join(self.temp_dir.name, "private-records"),
        })
        self.env.start()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        self.env.stop()
        self.temp_dir.cleanup()

    @staticmethod
    def pdf_bytes() -> bytes:
        return b"%PDF-1.7\n1 0 obj <<>> endobj\n%%EOF"

    def test_relative_local_upload_path_uses_vercel_tmp_database_directory(self):
        with patch.dict(os.environ, {
            "VERCEL": "1",
            "MEDISENSE_DB_PATH": os.path.join(self.temp_dir.name, "test.sqlite3"),
            "MEDISENSE_RECORDS_DIR": "backend/data/health-records",
        }):
            self.assertEqual(
                health_records.storage_root(),
                Path(self.temp_dir.name) / "health-records",
            )

    def test_upload_requires_explicit_consent(self):
        result = self.client.post("/api/health-records", files={"file": ("record.pdf", self.pdf_bytes(), "application/pdf")})
        self.assertEqual(result.status_code, 400)
        self.assertEqual(self.client.get("/api/health-records").json()["count"], 0)

    def test_upload_list_view_and_delete_private_file(self):
        result = self.client.post(
            "/api/health-records",
            files={"file": ("sensitive-name.pdf", self.pdf_bytes(), "text/plain")},
            data={"consent_to_save": "true", "title": "  Lab result\n  "},
        )
        self.assertEqual(result.status_code, 201)
        record = result.json()
        self.assertEqual(record["title"], "Lab result")
        self.assertEqual(record["mime_type"], "application/pdf")
        self.assertNotIn("stored_filename", record)
        internal = db.get_health_record(record["record_id"])
        path = Path(self.temp_dir.name) / "private-records" / internal["stored_filename"]
        self.assertTrue(path.is_file())
        self.assertNotIn("frontend", str(path))

        listed = self.client.get("/api/health-records").json()
        self.assertEqual(listed["count"], 1)
        self.assertEqual(listed["records"][0]["record_id"], record["record_id"])
        self.assertNotIn("stored_filename", listed["records"][0])

        viewed = self.client.get(f"/api/health-records/{record['record_id']}/file")
        self.assertEqual(viewed.status_code, 200)
        self.assertEqual(viewed.content, self.pdf_bytes())
        self.assertIn("sandbox", viewed.headers["content-security-policy"])
        self.assertEqual(viewed.headers["cache-control"], "private, no-store")
        self.assertEqual(viewed.headers["x-content-type-options"], "nosniff")

        self.assertEqual(self.client.delete(f"/api/health-records/{record['record_id']}").status_code, 204)
        self.assertFalse(path.exists())
        self.assertEqual(self.client.get("/api/health-records").json()["count"], 0)
        self.assertEqual(self.client.get(f"/api/health-records/{record['record_id']}/file").status_code, 404)

    def test_rejects_wrong_file_signature_and_invalid_assessment_link(self):
        invalid = self.client.post(
            "/api/health-records", files={"file": ("fake.pdf", b"not a pdf", "application/pdf")},
            data={"consent_to_save": "true"},
        )
        self.assertEqual(invalid.status_code, 415)
        missing_assessment = self.client.post(
            "/api/health-records", files={"file": ("record.pdf", self.pdf_bytes(), "application/pdf")},
            data={"consent_to_save": "true", "assessment_id": "not-found"},
        )
        self.assertEqual(missing_assessment.status_code, 404)

    def test_enforces_upload_size_limit(self):
        too_large = b"%PDF-1.7\n" + (b"x" * (10 * 1024 * 1024)) + b"%%EOF"
        response = self.client.post(
            "/api/health-records", files={"file": ("large.pdf", too_large, "application/pdf")},
            data={"consent_to_save": "true"},
        )
        self.assertEqual(response.status_code, 413)

    def test_assessment_deletion_detaches_linked_document(self):
        assessment = self.client.post("/api/assessment", json={
            "intake": {"description": "synthetic sample"}, "consent_to_save": True,
        }).json()
        uploaded = self.client.post(
            "/api/health-records", files={"file": ("record.pdf", self.pdf_bytes(), "application/pdf")},
            data={"consent_to_save": "true", "assessment_id": assessment["assessment_id"]},
        ).json()
        self.assertEqual(uploaded["assessment_id"], assessment["assessment_id"])
        self.client.delete(f"/api/assessment/{assessment['assessment_id']}")
        self.assertIsNone(self.client.get(f"/api/health-records/{uploaded['record_id']}").json()["assessment_id"])


if __name__ == "__main__":
    unittest.main()
