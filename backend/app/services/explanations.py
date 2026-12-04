"""Safety-first source retrieval and optional AI explanation orchestration."""

from __future__ import annotations

import re
from typing import Any

from app.schemas.assessment import AIExplanation
from app.services.ai_provider import AIProviderError, configured_provider
from app.services.knowledge import retrieve
from app.services.safety import evaluate_safety


LIMITATIONS = [
    "This research prototype is not a diagnosis, clinician, or emergency dispatch service.",
    "AI output is not medically validated. Use only synthetic, licensed, or properly de-identified data.",
    "Sources are a small locally maintained index and may be incomplete or not applicable to your region.",
]
NON_ADVISORY_PATTERN = re.compile(r"\b(diagnos\w*|likely|probably|you have|you are safe|take\s+\w+|dose|prescri\w*|treat\w*)\b", re.I)


def explain_report(report: dict[str, Any], provider: Any = None) -> AIExplanation:
    # Recompute from saved user inputs. Never accept the report's serialized safety summary as authority.
    user_report = report["user_report"]
    safety_rule_ids = {
        "severe_breathing_difficulty", "severe_chest_pain", "unconscious_or_unwakeable",
        "sudden_stroke_signs", "severe_uncontrolled_bleeding", "ongoing_seizure",
    }
    safety_answers = [
        {"question_id": answer["question_id"], "answer": answer.get("value", "unknown")}
        for answer in report.get("follow_up_answers", [])
        if answer.get("question_id") in safety_rule_ids
    ]
    follow_up_details = [
        answer["value"] for answer in report.get("follow_up_answers", [])
        if answer.get("question_id", "").startswith("detail_") and answer.get("value")
    ]
    safety = evaluate_safety(user_report["description"], safety_answers, follow_up_details)
    if safety["alerts"]:
        return AIExplanation(
            status="safety_warning_present", explanation=None, sources=[], model=None,
            limitations=LIMITATIONS + ["AI generation was skipped because a configured safety warning is present."],
            safety_evaluation=safety,
        )

    query = " ".join(filter(None, [user_report.get("description"), *[
        candidate.get("label", "") for candidate in report.get("symptom_extraction", {}).get("candidates", [])
    ]]))
    sources = retrieve(query)
    if not sources:
        return AIExplanation(
            status="no_sources", explanation=None, sources=[], model=None,
            limitations=LIMITATIONS + ["No matching locally indexed source was found; no AI answer was generated."],
            safety_evaluation=safety,
        )
    if provider is None:
        try:
            provider = configured_provider()
        except AIProviderError:
            provider = None
    if provider is None:
        return AIExplanation(
            status="provider_unavailable", explanation=None,
            sources=[{key: source[key] for key in ("id", "title", "publisher", "url", "checked_at")} for source in sources], model=None,
            limitations=LIMITATIONS + ["No AI provider is configured. Retrieved source metadata is available without an AI answer."],
            safety_evaluation=safety,
        )

    try:
        minimal_report = {
            "description": user_report.get("description", ""),
            "severity": user_report.get("severity"),
            "progression": user_report.get("progression"),
        }
        result = provider.explain(user_report=minimal_report, sources=sources)
        if NON_ADVISORY_PATTERN.search(result["explanation"]):
            raise AIProviderError("The response did not meet the non-advisory output rules.")
        if any(source_id not in {source["id"] for source in sources} for source_id in result["source_ids"]):
            raise AIProviderError("The response cited an unprovided source.")
    except (AIProviderError, KeyError, TypeError, ValueError):
        return AIExplanation(
            status="provider_unavailable", explanation=None, sources=[], model=None,
            limitations=LIMITATIONS + ["The provider was unavailable or its output failed validation; no AI answer is shown."],
            safety_evaluation=safety,
        )
    model_name = getattr(provider, "model", None)
    return AIExplanation(
        status="generated", explanation=result["explanation"], source_ids=result["source_ids"],
        model=model_name, limitations=LIMITATIONS, safety_evaluation=safety,
        sources=[{key: source[key] for key in ("id", "title", "publisher", "url", "checked_at")} for source in sources if source["id"] in result["source_ids"]],
    )
