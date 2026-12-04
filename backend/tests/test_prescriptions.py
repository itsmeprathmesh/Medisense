"""Prescription OCR and confirmation workflow tests with synthetic images only."""

import io
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from app import db
from app.main import app
from app.services.prescriptions import transcribe_image


def sample_png() -> bytes:
    image = Image.new("RGB", (1200, 300), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 90), "SAMPLE LABEL 123", fill="black", font=ImageFont.load_default(size=80))
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


class FakeOCREngine:
    def __call__(self, image):
        self.shape = image.shape
        return SimpleNamespace(
            txts=("SAMPLE LABEL 123", "unclear line"),
            scores=(0.93, 0.32),
            boxes=(np.array([[0, 0], [20, 0], [20, 10], [0, 10]]), np.array([[0, 20], [20, 20], [20, 30], [0, 30]])),
        )


class PrescriptionOCRServiceTests(unittest.TestCase):
    def test_transcription_returns_lines_boxes_and_low_confidence(self):
        engine = FakeOCREngine()
        result = transcribe_image(sample_png(), engine)
        self.assertEqual(result["status"], "needs_manual_review")
        self.assertEqual(result["extracted_text"], "SAMPLE LABEL 123\nunclear line")
        self.assertFalse(result["lines"][0]["low_confidence"])
        self.assertTrue(result["lines"][1]["low_confidence"])
        self.assertEqual(engine.shape[2], 3)
        self.assertIn("not whether a medicine", " ".join(result["limitations"]))

    def test_rejects_non_image_content(self):
        with self.assertRaises(ValueError):
            transcribe_image(b"not an image", FakeOCREngine())


class PrescriptionApiTests(unittest.TestCase):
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

    def test_ocr_requires_local_processing_consent_and_saves_nothing(self):
        content = sample_png()
        refused = self.client.post("/api/prescriptions/ocr", files={"file": ("synthetic.png", content, "image/png")})
        self.assertEqual(refused.status_code, 400)
        with patch("app.api.prescriptions.transcribe_image", return_value={
            "status": "needs_manual_review", "engine": "synthetic-test", "lines": [],
            "extracted_text": "SAMPLE LABEL", "limitations": ["manual review required"],
        }) as ocr:
            accepted = self.client.post(
                "/api/prescriptions/ocr", files={"file": ("synthetic.png", content, "image/png")},
                data={"consent_to_process": "true"},
            )
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(accepted.json()["extracted_text"], "SAMPLE LABEL")
        self.assertEqual(self.client.get("/api/prescriptions").json()["count"], 0)
        self.assertFalse(os.path.exists(os.path.join(self.temp_dir.name, "private-records")))
        ocr.assert_called_once()

    def test_corrected_text_requires_user_confirmation_and_save_consent(self):
        refused = self.client.post("/api/prescriptions", data={"confirmed_text": "SAMPLE LABEL"})
        self.assertEqual(refused.status_code, 400)
        response = self.client.post("/api/prescriptions", data={
            "confirmed_text": "Manual correction preserved exactly; not interpreted.",
            "user_confirmed": "true", "consent_to_save": "true",
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["confirmed_text"], "Manual correction preserved exactly; not interpreted.")
        self.assertTrue(response.json()["user_confirmed"])
        self.assertIsNone(response.json()["image_mime_type"])
        self.assertEqual(self.client.get("/api/prescriptions").json()["count"], 1)

    def test_confirmed_text_and_original_image_are_private_and_deletable(self):
        content = sample_png()
        saved = self.client.post("/api/prescriptions", data={
            "confirmed_text": "SAMPLE LABEL 123", "user_confirmed": "true", "consent_to_save": "true",
        }, files={"file": ("original.png", content, "image/png")})
        self.assertEqual(saved.status_code, 201)
        record = saved.json()
        self.assertEqual(record["image_mime_type"], "image/png")
        internal = db.get_prescription(record["prescription_id"])
        self.assertNotIn("original.png", internal["stored_filename"])
        viewed = self.client.get(f"/api/prescriptions/{record['prescription_id']}/file")
        self.assertEqual(viewed.status_code, 200)
        self.assertEqual(viewed.content, content)
        self.assertEqual(viewed.headers["cache-control"], "private, no-store")
        self.assertIn("sandbox", viewed.headers["content-security-policy"])
        self.assertEqual(self.client.delete(f"/api/prescriptions/{record['prescription_id']}").status_code, 204)
        self.assertEqual(self.client.get("/api/prescriptions").json()["count"], 0)
        self.assertEqual(self.client.get(f"/api/prescriptions/{record['prescription_id']}").status_code, 404)


if __name__ == "__main__":
    unittest.main()
