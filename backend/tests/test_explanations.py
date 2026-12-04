"""Safety-first AI orchestration and retrieval tests; no live provider calls."""

import os
import unittest
from unittest.mock import patch

from app.services.explanations import explain_report
from app.services.knowledge import retrieve


class FakeProvider:
    model = "synthetic-test-model"

    def __init__(self, result=None):
        self.result = result or {"explanation": "The reference lists chest pain and breathing problems among emergency warning signs.", "source_ids": ["medlineplus-emergency-signs-001927"]}
        self.calls = 0
        self.last_report = None

    def explain(self, *, user_report, sources):
        self.calls += 1
        self.last_report = user_report
        return self.result


def report(description, answers=None):
    return {
        "user_report": {"description": description, "severity": "unsure", "progression": "unsure", "medical_history": "private", "current_medicines": "private"},
        "symptom_extraction": {"candidates": []},
        "follow_up_answers": answers or [],
        "safety_evaluation": {"alerts": []},
    }


class KnowledgeAndExplanationTests(unittest.TestCase):
    def test_retrieval_returns_only_matching_local_source_metadata(self):
        found = retrieve("chest pain and breathing problems")
        self.assertEqual([item["id"] for item in found], ["medlineplus-emergency-signs-001927"])
        self.assertTrue(found[0]["url"].startswith("https://medlineplus.gov/"))
        self.assertEqual(retrieve("unrelated topic"), [])

    def test_safety_alert_skips_provider_even_if_serialized_report_says_none(self):
        provider = FakeProvider()
        saved = report("I have a cough", [{"question_id": "severe_chest_pain", "value": "yes", "status": "answered"}])
        result = explain_report(saved, provider)
        self.assertEqual(result.status, "safety_warning_present")
        self.assertEqual(result.safety_evaluation.alerts[0].rule_id, "severe_chest_pain")
        self.assertEqual(provider.calls, 0)

    def test_unmatched_topic_does_not_generate_an_uncited_answer(self):
        provider = FakeProvider()
        result = explain_report(report("my skin feels itchy"), provider)
        self.assertEqual(result.status, "no_sources")
        self.assertEqual(provider.calls, 0)

    def test_success_uses_minimized_report_and_verified_source_ids(self):
        provider = FakeProvider()
        result = explain_report(report("chest pain and breathing problems"), provider)
        self.assertEqual(result.status, "generated")
        self.assertEqual(result.model, "synthetic-test-model")
        self.assertEqual(result.sources[0].id, "medlineplus-emergency-signs-001927")
        self.assertNotIn("medical_history", provider.last_report)
        self.assertNotIn("current_medicines", provider.last_report)

    def test_non_advisory_guard_rejects_clinical_claim(self):
        provider = FakeProvider({"explanation": "You likely have a condition.", "source_ids": ["medlineplus-emergency-signs-001927"]})
        result = explain_report(report("chest pain and breathing problems"), provider)
        self.assertEqual(result.status, "provider_unavailable")
        self.assertIsNone(result.explanation)

    def test_disabled_provider_keeps_source_metadata_without_an_ai_answer(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "disabled"}, clear=False):
            result = explain_report(report("chest pain and breathing problems"))
        self.assertEqual(result.status, "provider_unavailable")
        self.assertEqual(result.sources[0].id, "medlineplus-emergency-signs-001927")
        self.assertIsNone(result.explanation)


if __name__ == "__main__":
    unittest.main()
