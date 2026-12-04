"""Independent deterministic warning rules for explicitly reported signs."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

SAFETY_RULESET_VERSION = "safety-rules-1.0"
CLINICAL_REVIEW_STATUS = "prototype_requires_qualified_clinician_review"
IMMEDIATE_ACTION = "Call local emergency services now. Do not wait for this prototype."


@dataclass(frozen=True)
class SafetyRule:
    id: str
    question: str
    warning_text: str
    phrases: tuple[str, ...]


SAFETY_RULES: tuple[SafetyRule, ...] = (
    SafetyRule(
        "severe_breathing_difficulty",
        "Are you experiencing severe difficulty breathing right now?",
        "You reported severe difficulty breathing.",
        ("severe difficulty breathing", "struggling to breathe", "cannot breathe", "can't breathe", "gasping for air", "severe shortness of breath"),
    ),
    SafetyRule(
        "severe_chest_pain",
        "Are you experiencing severe chest pain or pressure right now?",
        "You reported severe chest pain or pressure.",
        ("severe chest pain", "severe chest pressure", "crushing chest pain", "crushing chest pressure"),
    ),
    SafetyRule(
        "unconscious_or_unwakeable",
        "Is someone unconscious or unable to wake right now?",
        "You reported unconsciousness or inability to wake.",
        ("unconscious", "unconsciousness", "cannot wake", "can't wake", "unable to wake", "inability to wake", "will not wake", "won't wake"),
    ),
    SafetyRule(
        "sudden_stroke_signs",
        "Is there sudden facial drooping, arm weakness, or speech difficulty right now?",
        "You reported a sudden facial, arm, or speech change.",
        ("sudden facial drooping", "sudden face drooping", "sudden arm weakness", "sudden weakness in one arm", "sudden speech difficulty", "sudden trouble speaking"),
    ),
    SafetyRule(
        "severe_uncontrolled_bleeding",
        "Is there severe bleeding that will not stop right now?",
        "You reported severe uncontrolled bleeding.",
        ("severe uncontrolled bleeding", "bleeding won't stop", "bleeding will not stop", "severe bleeding that will not stop"),
    ),
    SafetyRule(
        "ongoing_seizure",
        "Is a seizure happening now or continuing right now?",
        "You reported an ongoing seizure.",
        ("ongoing seizure", "seizure happening now", "currently having a seizure", "seizure is continuing"),
    ),
)

SAFETY_QUESTIONS = tuple(
    {
        "id": rule.id,
        "prompt": rule.question,
        "purpose": "safety_screen",
        "response_type": "yes_no_unknown",
        "choices": ["yes", "no", "unknown", "skipped"],
        "reason": "This is a configured warning-sign question; an unknown or skipped answer remains unresolved.",
        "state": "asked",
    }
    for rule in SAFETY_RULES
)

_NEGATION = ("no", "not", "without", "never", "don't", "dont", "didn't", "didnt", "नहीं", "नही", "न", "नाही")
_UNCERTAINTY = (
    "maybe", "might", "possibly", "perhaps", "unsure", "not sure", "don't know",
    "dont know", "do not know", "कदाचित", "शायद", "बहुधा",
)
_BOUNDARY = re.compile(r"[.!?;\n]+")


def _normalize(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold()


def _phrase_pattern(phrase: str) -> re.Pattern[str]:
    return re.compile(r"(?<!\w)" + re.escape(_normalize(phrase)).replace(r"\ ", r"\s+") + r"(?!\w)", re.UNICODE)


def _nearby_marker(before: str, after: str, markers: tuple[str, ...]) -> bool:
    nearby = " " + " ".join(before.split()[-5:]) + " " + " ".join(after.split()[:3]) + " "
    return any(re.search(rf"(?<!\w){re.escape(marker)}(?!\w)", nearby) for marker in markers)


def _text_evidence(text: str, source: str) -> dict[str, list[dict[str, str]]]:
    normalized = _normalize(text)
    found: dict[str, list[dict[str, str]]] = {}
    for rule in SAFETY_RULES:
        for phrase in rule.phrases:
            for match in _phrase_pattern(phrase).finditer(normalized):
                sentence_start = max((part.end() for part in _BOUNDARY.finditer(normalized, 0, match.start())), default=0)
                sentence_end_match = _BOUNDARY.search(normalized, match.end())
                sentence_end = sentence_end_match.start() if sentence_end_match else len(normalized)
                before = normalized[sentence_start:match.start()]
                after = normalized[match.end():sentence_end]
                uncertain = _nearby_marker(before, after, _UNCERTAINTY)
                negated = _nearby_marker(before, after, _NEGATION)
                state = "uncertain" if uncertain else "negated" if negated else "present"
                evidence = {"source": source, "matched_text": text[match.start():match.end()], "state": state}
                found.setdefault(rule.id, []).append(evidence)
    return found


def evaluate_safety(
    description: str,
    answers: list[dict[str, str]] | None = None,
    follow_up_details: list[str] | None = None,
) -> dict[str, Any]:
    """Preserve all positive evidence; missing/unknown answers never mean no."""
    answers_by_rule: dict[str, list[str]] = {}
    for answer in answers or []:
        question_id = answer.get("question_id", "")
        value = answer.get("answer", "unknown")
        if question_id in {rule.id for rule in SAFETY_RULES}:
            answers_by_rule.setdefault(question_id, []).append(value)

    text_matches = _text_evidence(description, "user_description")
    for index, detail in enumerate(follow_up_details or []):
        for rule_id, evidence in _text_evidence(detail, f"follow_up_detail_{index + 1}").items():
            text_matches.setdefault(rule_id, []).extend(evidence)

    alerts: list[dict[str, Any]] = []
    unresolved: list[str] = []
    for rule in SAFETY_RULES:
        values = answers_by_rule.get(rule.id, [])
        evidence = text_matches.get(rule.id, [])
        positive_text = [item for item in evidence if item["state"] == "present"]
        negative_text = [item for item in evidence if item["state"] == "negated"]
        uncertain_text = [item for item in evidence if item["state"] == "uncertain"]
        yes_answer = "yes" in values
        no_answer = "no" in values
        positive = yes_answer or bool(positive_text)
        conflict = (yes_answer and no_answer) or (positive and no_answer) or (positive and bool(negative_text))

        combined_evidence = list(positive_text)
        if yes_answer:
            combined_evidence.append({"source": "follow_up_answer", "matched_text": f"{rule.id}=yes", "state": "present"})
        if no_answer:
            combined_evidence.append({"source": "follow_up_answer", "matched_text": f"{rule.id}=no", "state": "negated"})
        combined_evidence.extend(uncertain_text)
        if negative_text:
            combined_evidence.extend(negative_text)

        if positive:
            alerts.append({
                "rule_id": rule.id,
                "warning_text": rule.warning_text,
                "evidence": combined_evidence,
                "recommended_action": IMMEDIATE_ACTION,
                "conflicting_evidence": conflict,
            })

        explicit_no = (bool(values) and all(value == "no" for value in values)) or (
            bool(negative_text) and not positive_text and not uncertain_text and not values
        )
        if not positive and (not explicit_no or uncertain_text):
            unresolved.append(rule.id)

    if alerts:
        status = "warnings_present"
    elif unresolved:
        status = "incomplete"
    else:
        status = "no_configured_warning_reported"

    return {
        "status": status,
        "ruleset_version": SAFETY_RULESET_VERSION,
        "clinical_review_status": CLINICAL_REVIEW_STATUS,
        "alerts": alerts,
        "unresolved_rule_ids": unresolved,
        "limitations": "These configured examples are not a complete triage protocol. No alert detected does not mean safe.",
    }
