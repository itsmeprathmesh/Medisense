"""HTTP integration tests for the local assessment workflow and SQLite persistence."""

import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


class AssessmentApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"MEDISENSE_DB_PATH": os.path.join(self.temp_dir.name, "test.sqlite3")})
        self.env.start()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        self.env.stop()
        self.temp_dir.cleanup()

    def test_extract_and_followup_routes(self) -> None:
        extraction = self.client.post("/api/symptoms/extract", json={"description": "मुझे बुखार है"})
        self.assertEqual(extraction.status_code, 200)
        self.assertEqual(extraction.json()["candidates"][0]["id"], "fever")

        followup = self.client.post(
            "/api/symptoms/follow-up",
            json={"symptom_ids": ["fever", "<unreviewed question>"], "missing_fields": ["duration"]},
        )
        self.assertEqual(followup.status_code, 200)
        self.assertLessEqual(len(followup.json()["questions"]), 8)
        self.assertEqual(sum(q["purpose"] == "safety_screen" for q in followup.json()["questions"]), 6)
        self.assertFalse(any("unreviewed" in q["prompt"] for q in followup.json()["questions"]))

    def test_safety_route_evaluates_backend_rules(self) -> None:
        response = self.client.post(
            "/api/safety/evaluate",
            json={"description": "", "answers": [{"question_id": "severe_chest_pain", "answer": "yes"}]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["alerts"][0]["rule_id"], "severe_chest_pain")

    def test_assessment_requires_consent_then_persists_retrieves_and_deletes(self) -> None:
        payload = {
            "intake": {"description": "fever and cough", "duration": "today", "severity": "unsure", "progression": "unsure"},
            "safety_answers": [{"question_id": "ongoing_seizure", "answer": "yes"}],
            "consent_to_save": False,
        }
        refused = self.client.post("/api/assessment", json=payload)
        self.assertEqual(refused.status_code, 400)
        self.assertEqual(self.client.get("/api/assessments").json()["count"], 0)

        payload["consent_to_save"] = True
        created = self.client.post("/api/assessment", json=payload)
        self.assertEqual(created.status_code, 201)
        report = created.json()
        self.assertEqual(report["user_report"]["description"], "fever and cough")
        self.assertEqual(report["safety_evaluation"]["alerts"][0]["rule_id"], "ongoing_seizure")
        assessment_id = report["assessment_id"]

        self.assertEqual(self.client.get(f"/api/assessment/{assessment_id}").json(), report)
        self.assertEqual(self.client.get("/api/assessments").json()["count"], 1)
        deleted = self.client.delete(f"/api/assessment/{assessment_id}")
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(self.client.get(f"/api/assessment/{assessment_id}").status_code, 404)

    def test_api_rejects_invalid_and_unrecognized_input(self) -> None:
        blank = self.client.post("/api/symptoms/extract", json={"description": "   "})
        self.assertEqual(blank.status_code, 422)
        invalid_rule = self.client.post("/api/safety/evaluate", json={
            "answers": [{"question_id": "fake_rule", "answer": "yes"}],
        })
        self.assertEqual(invalid_rule.status_code, 422)

    def test_client_cannot_submit_a_safety_summary_that_suppresses_engine_alerts(self) -> None:
        response = self.client.post("/api/assessment", json={
            "intake": {"description": "struggling to breathe"},
            "safety_answers": [{"question_id": "severe_breathing_difficulty", "answer": "yes"}],
            "safety_evaluation": {"alerts": []},
            "consent_to_save": True,
        })
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/api/assessments").json()["count"], 0)

    def test_answered_followups_are_merged_as_user_reported_fields(self) -> None:
        response = self.client.post("/api/assessment", json={
            "intake": {"description": "fever", "onset": "this morning", "duration": "one day"},
            "follow_up_answers": [
                {"question_id": "severity", "status": "answered", "value": "moderate"},
                {"question_id": "progression", "status": "answered", "value": "worsening"},
            ],
            "consent_to_save": True,
        })
        self.assertEqual(response.status_code, 201)
        report = response.json()
        self.assertEqual(report["user_report"]["severity"], "moderate")
        self.assertEqual(report["user_report"]["progression"], "worsening")
        self.assertNotIn("missing_severity", report["uncertainties"])

    def test_ai_explanation_requires_separate_external_sharing_consent(self) -> None:
        created = self.client.post("/api/assessment", json={
            "intake": {"description": "chest pain and breathing problems"},
            "safety_answers": [
                {"question_id": rule_id, "answer": "no"}
                for rule_id in (
                    "severe_breathing_difficulty", "severe_chest_pain", "unconscious_or_unwakeable",
                    "sudden_stroke_signs", "severe_uncontrolled_bleeding", "ongoing_seizure",
                )
            ],
            "consent_to_save": True,
        })
        assessment_id = created.json()["assessment_id"]
        refused = self.client.post("/api/ai/explain", json={"assessment_id": assessment_id})
        self.assertEqual(refused.status_code, 400)
        self.assertEqual(self.client.post("/api/ai/explain", json={
            "assessment_id": assessment_id, "consent_to_send": True,
        }).status_code, 200)

    def test_ai_endpoint_preserves_safety_warning_and_does_not_call_provider(self) -> None:
        created = self.client.post("/api/assessment", json={
            "intake": {"description": "severe chest pain"},
            "consent_to_save": True,
        })
        result = self.client.post("/api/ai/explain", json={
            "assessment_id": created.json()["assessment_id"], "consent_to_send": True,
        })
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["status"], "safety_warning_present")
        self.assertEqual(result.json()["safety_evaluation"]["alerts"][0]["rule_id"], "severe_chest_pain")

    def test_ai_endpoint_rejects_unknown_assessment(self) -> None:
        response = self.client.post("/api/ai/explain", json={
            "assessment_id": "missing", "consent_to_send": True,
        })
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
