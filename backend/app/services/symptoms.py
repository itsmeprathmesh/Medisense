"""Transparent, limited-vocabulary symptom phrase matching."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any


EXTRACTION_VERSION = "symptom-vocabulary-1.0"
EXTRACTION_LIMITATION = (
    "Prototype phrase matching only. The vocabulary is limited, not clinically reviewed, "
    "and not a diagnosis. Unsupported wording remains unclassified."
)


@dataclass(frozen=True)
class Phrase:
    text: str
    language: str


@dataclass(frozen=True)
class SymptomTerm:
    id: str
    label: str
    phrases: tuple[Phrase, ...]


VOCABULARY: tuple[SymptomTerm, ...] = (
    SymptomTerm("fever", "Fever", (Phrase("fever", "en"), Phrase("feaver", "en"), Phrase("बुखार", "hi"), Phrase("ताप", "und"))),
    SymptomTerm("headache", "Headache", (Phrase("headache", "en"), Phrase("head ache", "en"), Phrase("headace", "en"), Phrase("सिरदर्द", "hi"), Phrase("सर दर्द", "hi"), Phrase("डोकेदुखी", "mr"))),
    SymptomTerm("cough", "Cough", (Phrase("coughing", "en"), Phrase("cough", "en"), Phrase("खांसी", "hi"), Phrase("खोकला", "mr"))),
    SymptomTerm("breathlessness", "Breathing difficulty", (Phrase("shortness of breath", "en"), Phrase("breathlessness", "en"), Phrase("breathless", "en"), Phrase("सांस लेने में तकलीफ", "hi"), Phrase("सांस फूलना", "hi"), Phrase("श्वास घेण्यास त्रास", "mr"), Phrase("धाप लागणे", "mr"))),
    SymptomTerm("chest_pain", "Chest pain", (Phrase("chest pain", "en"), Phrase("chest ache", "en"), Phrase("सीने में दर्द", "hi"), Phrase("छाती में दर्द", "hi"), Phrase("छातीत दुखणे", "mr"))),
    SymptomTerm("abdominal_pain", "Abdominal pain", (Phrase("abdominal pain", "en"), Phrase("stomach pain", "en"), Phrase("belly pain", "en"), Phrase("पेट में दर्द", "hi"), Phrase("पेट दर्द", "hi"), Phrase("पोटात दुखणे", "mr"), Phrase("पोटदुखी", "mr"))),
    SymptomTerm("nausea", "Nausea", (Phrase("nausea", "en"), Phrase("मिचली", "hi"), Phrase("उबकाई", "hi"), Phrase("मळमळ", "mr"))),
    SymptomTerm("vomiting", "Vomiting", (Phrase("vomiting", "en"), Phrase("throwing up", "en"), Phrase("उल्टी", "hi"), Phrase("उलटी", "mr"), Phrase("उलट्या", "mr"))),
    SymptomTerm("dizziness", "Dizziness", (Phrase("dizziness", "en"), Phrase("dizzy", "en"), Phrase("चक्कर", "und"), Phrase("गरगरणे", "mr"))),
    SymptomTerm("fatigue", "Fatigue", (Phrase("fatigue", "en"), Phrase("tiredness", "en"), Phrase("थकान", "hi"), Phrase("थकवा", "mr"))),
    SymptomTerm("diarrhea", "Diarrhea", (Phrase("diarrhea", "en"), Phrase("diarrhoea", "en"), Phrase("loose motions", "en"), Phrase("दस्त", "hi"), Phrase("जुलाब", "mr"))),
)

_NEGATION = (
    "no", "not", "without", "denies", "deny", "never", "don't", "dont", "didn't", "didnt",
    "नहीं", "नही", "न", "नाही", "नव्हता", "नव्हती",
)
_UNCERTAINTY = (
    "maybe", "might", "possibly", "perhaps", "unsure", "not sure", "don't know", "dont know", "do not know", "कदाचित", "शायद", "बहुधा",
)
_BOUNDARY = re.compile(r"[.!?;\n]+")


def _normalize(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold()


def _phrase_pattern(phrase: str) -> re.Pattern[str]:
    chunks = re.split(r"\s+", re.escape(_normalize(phrase)))
    return re.compile(r"(?<!\w)" + r"\s+".join(chunks) + r"(?!\w)", re.UNICODE)


def _nearby_marker(before: str, after: str, markers: tuple[str, ...]) -> bool:
    nearby = " " + " ".join(before.split()[-5:]) + " " + " ".join(after.split()[:3]) + " "
    return any(re.search(rf"(?<!\w){re.escape(marker)}(?!\w)", nearby) for marker in markers)


def _context_status(text: str, start: int, end: int) -> str:
    normalized = _normalize(text)
    segment_start = max((match.end() for match in _BOUNDARY.finditer(normalized, 0, start)), default=0)
    segment_end_match = _BOUNDARY.search(normalized, end)
    segment_end = segment_end_match.start() if segment_end_match else len(normalized)
    before = normalized[segment_start:start]
    after = normalized[end:segment_end]
    if _nearby_marker(before, after, _UNCERTAINTY):
        return "uncertain"
    if _nearby_marker(before, after, _NEGATION):
        return "negated"
    return "present"


def extract_symptoms(description: str) -> dict[str, Any]:
    """Return matches without dropping the original wording or guessing diagnoses."""
    normalized = _normalize(description)
    candidates: list[dict[str, Any]] = []
    languages: set[str] = set()

    for term in VOCABULARY:
        occurrences: list[dict[str, str]] = []
        for phrase in term.phrases:
            for match in _phrase_pattern(phrase.text).finditer(normalized):
                state = _context_status(normalized, match.start(), match.end())
                occurrences.append({
                    "matched_text": description[match.start():match.end()],
                    "language": phrase.language,
                    "status": state,
                })
                if phrase.language != "und":
                    languages.add(phrase.language)
        if not occurrences:
            continue
        states = {item["status"] for item in occurrences}
        if "present" in states and ("negated" in states or "uncertain" in states):
            status = "conflicting"
        elif "present" in states:
            status = "present"
        elif "uncertain" in states:
            status = "uncertain"
        else:
            status = "negated"
        candidates.append({"id": term.id, "label": term.label, "status": status, "matches": occurrences})

    ordered_languages = sorted(languages)
    language = ordered_languages[0] if len(ordered_languages) == 1 else "mixed" if ordered_languages else "unknown"
    return {
        "original_text": description,
        "language": language,
        "languages_detected": ordered_languages,
        "candidates": candidates,
        "unclassified_text": description if not candidates else None,
        "vocabulary_version": EXTRACTION_VERSION,
        "limitations": EXTRACTION_LIMITATION,
    }
