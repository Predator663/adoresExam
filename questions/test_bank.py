"""Checks on the ready-made question bank. No database needed: every question is generated and run through the real validator."""
from django.test import SimpleTestCase

from questions import bank
from questions.validation import validate_question

TARGET = 300


class BankTests(SimpleTestCase):
    def specs(self, key):
        return bank.build(key, TARGET, 5)

    def test_every_subject_makes_enough_valid_unique_questions(self):
        for key in bank.SUBJECTS:
            specs = self.specs(key)
            self.assertGreaterEqual(len(specs), 150, key)
            prompts = [s["prompt"].lower() for s in specs]
            self.assertEqual(len(prompts), len(set(prompts)), f"{key}: duplicate prompts")
            for s in specs:
                self.assertIn(s["form"], (1, 2, 3, 4))
                self.assertIn(s["difficulty"], ("easy", "medium", "hard"))
                self.assertTrue(s["topic"] and s["subtopic"] and s["explanation"])
                validate_question(s["qtype"], s["content"], s["answer"], s["prompt"])

    def test_multiple_choice_has_one_correct_distinct_option(self):
        for key in bank.SUBJECTS:
            for s in self.specs(key):
                if s["qtype"] == "mcq_single":
                    texts = [o["text"] for o in s["content"]["options"]]
                    self.assertEqual(len(texts), len(set(texts)), s["prompt"])
                    self.assertIn(s["answer"]["correct"], [o["id"] for o in s["content"]["options"]])

    def test_same_seed_same_bank(self):
        self.assertEqual([s["prompt"] for s in bank.build("physics", 100, 3)], [s["prompt"] for s in bank.build("physics", 100, 3)])

    def test_known_facts(self):
        qs = {s["prompt"]: s for s in bank.build("geography", 600, 1)}
        s = qs["What is the capital city of Tanzania?"]
        right = [o["text"] for o in s["content"]["options"] if o["id"] == s["answer"]["correct"]]
        self.assertEqual(right, ["Dodoma"])
