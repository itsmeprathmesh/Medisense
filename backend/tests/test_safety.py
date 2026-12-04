"""Positive, negative, unknown, conflicting, and multi-alert safety tests."""

import unittest

from app.services.reports import build_report
from app.services.safety import SAFETY_RULES, evaluate_safety
from app.services.symptoms import extract_symptoms


def answer(rule_id: str, value: str) -> dict[str, str]:
    return {"question_id": rule_id, "answer": value}


class SafetyEngineTests(unittest.TestCase):
    def test_explicit_positive_triggers_immediate_action(self) -> None:
        result = evaluate_safety("", [answer("severe_breathing_difficulty", "yes")])
        self.assertEqual(result["status"], "warnings_present")
        self.assertEqual(result["alerts"][0]["rule_id"], "severe_breathing_difficulty")
        self.assertIn("Call local emergency services now", result["alerts"][0]["recommended_action"])

    def test_explicit_text_positive_triggers_without_client_safety_result(self) -> None:
        result = evaluate_safety("I am struggling to breathe.")
        self.assertEqual([alert["rule_id"] for alert in result["alerts"]], ["severe_breathing_difficulty"])

    def test_unconsciousness_wording_triggers_the_configured_rule(self) -> None:
        result = evaluate_safety("The person is experiencing unconsciousness.")
        self.assertEqual([alert["rule_id"] for alert in result["alerts"]], ["unconscious_or_unwakeable"])

    def test_sudden_stroke_sign_phrase_triggers_the_configured_rule(self) -> None:
        result = evaluate_safety("There is sudden facial drooping.")
        self.assertEqual([alert["rule_id"] for alert in result["alerts"]], ["sudden_stroke_signs"])

    def test_follow_up_detail_can_trigger_a_warning(self) -> None:
        result = evaluate_safety("headache", [], ["I am struggling to breathe."])
        self.assertEqual(result["alerts"][0]["rule_id"], "severe_breathing_difficulty")
        self.assertEqual(result["alerts"][0]["evidence"][0]["source"], "follow_up_detail_1")

    def test_explicit_negative_does_not_create_alert(self) -> None:
        result = evaluate_safety("I do not have severe chest pain.")
        self.assertEqual(result["alerts"], [])
        self.assertNotIn("severe_chest_pain", result["unresolved_rule_ids"])

    def test_unknown_and_missing_remain_unresolved(self) -> None:
        unknown = evaluate_safety("", [answer("severe_chest_pain", "unknown")])
        missing = evaluate_safety("")
        self.assertEqual(unknown["status"], "incomplete")
        self.assertIn("severe_chest_pain", unknown["unresolved_rule_ids"])
        self.assertEqual(set(missing["unresolved_rule_ids"]), {rule.id for rule in SAFETY_RULES})

    def test_conflicting_answers_preserve_positive_alert(self) -> None:
        result = evaluate_safety("", [
            answer("severe_chest_pain", "no"),
            answer("severe_chest_pain", "yes"),
        ])
        self.assertEqual(len(result["alerts"]), 1)
        self.assertTrue(result["alerts"][0]["conflicting_evidence"])

    def test_multiple_positive_rules_are_all_preserved(self) -> None:
        result = evaluate_safety("", [
            answer("severe_chest_pain", "yes"),
            answer("severe_uncontrolled_bleeding", "yes"),
        ])
        self.assertEqual(
            {alert["rule_id"] for alert in result["alerts"]},
            {"severe_chest_pain", "severe_uncontrolled_bleeding"},
        )

    def test_text_and_answer_conflict_keeps_warning(self) -> None:
        result = evaluate_safety(
            "I have severe chest pain.",
            [answer("severe_chest_pain", "no")],
        )
        self.assertEqual(len(result["alerts"]), 1)
        self.assertTrue(result["alerts"][0]["conflicting_evidence"])

    def test_uncertain_phrase_is_not_promoted_to_positive(self) -> None:
        result = evaluate_safety("Maybe I have severe chest pain.")
        self.assertEqual(result["alerts"], [])
        self.assertIn("severe_chest_pain", result["unresolved_rule_ids"])

    def test_unrelated_negation_does_not_hide_a_later_positive_phrase(self) -> None:
        result = evaluate_safety("I don't know. I am having severe chest pain.")
        self.assertEqual([alert["rule_id"] for alert in result["alerts"]], ["severe_chest_pain"])

    def test_report_keeps_engine_alerts_unchanged(self) -> None:
        safety = evaluate_safety("", [answer("ongoing_seizure", "yes")])
        report = build_report(
            {"description": ""},
            extract_symptoms(""),
            [],
            safety,
        )
        self.assertEqual(report["safety_evaluation"], safety)
        self.assertEqual(report["next_steps"], [safety["alerts"][0]["recommended_action"]])
        self.assertEqual(report["sources"], [])
        self.assertFalse(any("risk_score" in key for key in report))

    def test_report_uncertainties_are_not_repeated_for_safety_and_missing_fields(self) -> None:
        safety = evaluate_safety("", [])
        followups = [
            {"question_id": rule.id, "prompt": rule.question, "status": "unknown", "value": "unknown"}
            for rule in SAFETY_RULES
        ] + [{"question_id": "severity", "prompt": "Severity?", "status": "asked", "value": None}]
        report = build_report({"description": "", "severity": None}, extract_symptoms(""), followups, safety)
        self.assertEqual(len(report["uncertainties"]), len(set(report["uncertainties"])))
        self.assertEqual(report["uncertainties"].count("missing_severity"), 1)


if __name__ == "__main__":
    unittest.main()
