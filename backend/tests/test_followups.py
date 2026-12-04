"""Configured adaptive question tests."""

import unittest

from app.services.followups import select_follow_up_questions
from app.services.safety import SAFETY_QUESTIONS


class FollowUpTests(unittest.TestCase):
    def test_selects_symptom_relevant_questions_and_safety_screen(self) -> None:
        adaptive = select_follow_up_questions(["headache", "fever"], ["duration"])
        questions = [*SAFETY_QUESTIONS, *adaptive["questions"]]
        self.assertEqual(len(SAFETY_QUESTIONS), 6)
        self.assertIn("duration", {question["id"] for question in questions})
        self.assertLessEqual(len(questions), 8)

    def test_previously_asked_questions_are_not_duplicated(self) -> None:
        first = select_follow_up_questions(["headache"], ["duration"])
        asked_ids = [question["id"] for question in first["questions"]]
        second = select_follow_up_questions(["headache"], ["duration"], asked_ids)
        self.assertEqual(second["questions"], [])

    def test_question_count_is_bounded(self) -> None:
        result = select_follow_up_questions(
            ["fever", "cough", "headache", "vomiting"],
            ["onset", "duration", "severity", "progression"],
        )
        self.assertLessEqual(len(result["questions"]), 2)
        self.assertIn("stop_condition", result)


if __name__ == "__main__":
    unittest.main()
