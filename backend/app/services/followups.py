"""Versioned, bounded follow-up question configuration."""

from __future__ import annotations

from typing import Any

FOLLOW_UP_VERSION = "follow-up-1.0"
MAX_ADAPTIVE_QUESTIONS = 2

FIELD_QUESTIONS: dict[str, dict[str, Any]] = {
    "onset": {"prompt": "When did this concern begin?", "response_type": "free_text"},
    "duration": {"prompt": "How long have you experienced this concern?", "response_type": "free_text"},
    "severity": {
        "prompt": "How would you describe the severity you are experiencing?",
        "response_type": "choice",
        "choices": ["mild", "moderate", "severe", "unsure"],
    },
    "progression": {
        "prompt": "How has this concern changed?",
        "response_type": "choice",
        "choices": ["improving", "unchanged", "worsening", "unsure"],
    },
}


def select_follow_up_questions(
    symptom_ids: list[str],
    missing_fields: list[str],
    previous_question_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Select only configured questions, bound the total, and exclude repeats."""
    previously_asked = set(previous_question_ids or [])
    questions: list[dict[str, Any]] = []

    for field_name in ("onset", "duration", "severity", "progression"):
        if field_name not in missing_fields or field_name in previously_asked:
            continue
        config = FIELD_QUESTIONS[field_name]
        questions.append({
            "id": field_name,
            "prompt": config["prompt"],
            "purpose": "clarification",
            "response_type": config["response_type"],
            "choices": config.get("choices", []),
            "reason": "This information was not provided in the intake.",
            "state": "asked",
        })
        if len(questions) >= MAX_ADAPTIVE_QUESTIONS:
            break

    adaptive_count = 0
    for symptom_id in dict.fromkeys(symptom_ids):
        question_id = f"detail_{symptom_id}"
        if question_id in previously_asked:
            continue
        if adaptive_count + len(questions) >= MAX_ADAPTIVE_QUESTIONS:
            break
        label = symptom_id.replace("_", " ")
        questions.append({
            "id": question_id,
            "prompt": f"Would you like to add any detail about {label}?",
            "purpose": "clarification",
            "response_type": "free_text_optional",
            "choices": [],
            "reason": f"A phrase match for {label} was found; additional detail remains user-provided.",
            "state": "asked",
        })
        adaptive_count += 1

    questions = questions[:MAX_ADAPTIVE_QUESTIONS]
    return {
        "configuration_version": FOLLOW_UP_VERSION,
        "questions": questions,
        "stop_condition": "No more than eight configured clarification questions are selected per request.",
        "limitations": "Question wording is a prototype configuration and requires clinical review before clinical use.",
    }
