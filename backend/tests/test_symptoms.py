"""Deterministic phrase extraction tests."""

import unittest

from app.services.symptoms import extract_symptoms


class SymptomExtractionTests(unittest.TestCase):
    def test_spelling_variation_is_transparent(self) -> None:
        result = extract_symptoms("I have a headace and cough.")
        states = {candidate["id"]: candidate["status"] for candidate in result["candidates"]}
        self.assertEqual(states, {"headache": "present", "cough": "present"})
        self.assertEqual(result["candidates"][0]["matches"][0]["matched_text"], "headace")
        self.assertEqual(result["original_text"], "I have a headace and cough.")

    def test_negation_is_not_reported_as_present(self) -> None:
        result = extract_symptoms("I do not have a fever and no cough.")
        states = {candidate["id"]: candidate["status"] for candidate in result["candidates"]}
        self.assertEqual(states, {"fever": "negated", "cough": "negated"})

    def test_spelling_variant_and_explicit_uncertainty_are_preserved(self) -> None:
        result = extract_symptoms("I have a feaver, but I don't know about headache.")
        states = {candidate["id"]: candidate["status"] for candidate in result["candidates"]}
        self.assertEqual(states, {"fever": "present", "headache": "uncertain"})

    def test_positive_and_negated_occurrences_are_conflicting(self) -> None:
        result = extract_symptoms("I have a headache. I do not have a headache.")
        self.assertEqual(result["candidates"][0]["status"], "conflicting")

    def test_ambiguous_phrase_is_marked_uncertain(self) -> None:
        result = extract_symptoms("Maybe I have a headache.")
        self.assertEqual(result["candidates"][0]["status"], "uncertain")

    def test_hindi_and_english_phrases_are_reported_as_mixed(self) -> None:
        result = extract_symptoms("मुझे बुखार है और cough भी है")
        self.assertEqual(result["language"], "mixed")
        self.assertEqual(result["languages_detected"], ["en", "hi"])
        self.assertEqual({item["id"] for item in result["candidates"]}, {"fever", "cough"})

    def test_marathi_phrases_are_recognized(self) -> None:
        result = extract_symptoms("मला डोकेदुखी आणि थकवा आहे")
        self.assertEqual(result["language"], "mr")
        self.assertEqual({item["id"] for item in result["candidates"]}, {"headache", "fatigue"})

    def test_unsupported_text_stays_unclassified_and_preserved(self) -> None:
        original = "Something unusual that is not in the supported vocabulary"
        result = extract_symptoms(original)
        self.assertEqual(result["candidates"], [])
        self.assertEqual(result["unclassified_text"], original)
        self.assertEqual(result["original_text"], original)


if __name__ == "__main__":
    unittest.main()
