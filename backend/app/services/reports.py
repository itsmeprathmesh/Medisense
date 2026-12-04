"""Structured report construction that carries safety warnings verbatim."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


REPORT_LIMITATIONS = [
    "This is a research prototype, not a diagnosis, medical device, clinician, or emergency dispatch service.",
    "Symptom phrase matching is limited and not clinically validated. Unrecognized text is not evidence that a symptom is absent.",
    "The configured warning rules are incomplete and require qualified clinician review before any clinical use.",
    "Missing, unknown, and skipped information is not interpreted as a negative answer or as safe.",
    "No AI-generated medical advice, clinical source, confidence value, or diagnosis is included in this report.",
]


def build_report(
    user_report: dict[str, Any],
    symptom_extraction: dict[str, Any],
    follow_up_answers: list[dict[str, Any]],
    safety_evaluation: dict[str, Any],
) -> dict[str, Any]:
    """Create a report with exact positive warnings from the deterministic engine."""
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    safety_ids = {
        "severe_breathing_difficulty",
        "severe_chest_pain",
        "unconscious_or_unwakeable",
        "sudden_stroke_signs",
        "severe_uncontrolled_bleeding",
        "ongoing_seizure",
    }
    field_ids = {"onset", "duration", "severity", "progression"}
    uncertainties = [
        f"followup:{answer['question_id']}:{answer['status']}"
        for answer in follow_up_answers
        if answer["question_id"] not in safety_ids
        and answer["question_id"] not in field_ids
        and answer["status"] in {"asked", "unknown", "skipped"}
    ]
    uncertainties.extend(
        f"safety:{rule_id}" for rule_id in safety_evaluation["unresolved_rule_ids"]
    )
    uncertainties.extend(
        f"missing_{field_name}"
        for field_name in ("onset", "duration", "severity", "progression")
        if not user_report.get(field_name)
    )
    if symptom_extraction["unclassified_text"]:
        uncertainties.append("symptom_text_unclassified")

    uncertainties = list(dict.fromkeys(uncertainties))

    return {
        "assessment_id": str(uuid4()),
        "created_at": timestamp,
        "user_report": user_report,
        "symptom_extraction": symptom_extraction,
        "follow_up_answers": follow_up_answers,
        # This object is authored only by the backend safety engine and copied unchanged.
        "safety_evaluation": safety_evaluation,
        "uncertainties": uncertainties,
        "next_steps": (
            [alert["recommended_action"] for alert in safety_evaluation["alerts"]]
            if safety_evaluation["alerts"]
            else []
        ),
        "sources": [],
        "limitations": REPORT_LIMITATIONS,
    }
