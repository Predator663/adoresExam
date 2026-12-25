"""The question bank: thousands of practice questions with answers that are right by construction.

Maths, Physics and Chemistry calculations are generated from random numbers and the answer is COMPUTED (never typed), so it cannot be wrong.
Facts (Biology, Geography, Civics, Bible Knowledge, and the fact parts of the sciences) come from small tables written by hand, one fact per row; every
wrong option is another true fact from the same table, so a wrong option is never accidentally right.

Nothing in this package touches Django: it only builds plain dictionaries. `manage.py seed_question_bank` validates and saves them.
"""

import importlib
import random

# command name -> (module, Subject name used in the school, default number of questions)
SUBJECTS = {
    "mathematics": ("maths", "Mathematics", 3000),
    "physics": ("physics", "Physics", 1500),
    "chemistry": ("chemistry", "Chemistry", 1500),
    "biology": ("biology", "Biology", 1500),
    "geography": ("geography", "Geography", 1500),
    "civics": ("civics", "Civics", 1000),
    "bible": ("bible", "Bible Knowledge", 1000),
}
ALIASES = {"maths": "mathematics", "math": "mathematics", "bible knowledge": "bible", "bkn": "bible"}
MARKER = "⁣"  # invisible character at the end of a seeded question's explanation, so --remove-seeded can find exactly these


def build(key, target, seed=1):
    """Return the question specs for one subject (a list of dicts). Pure Python; the same seed gives the same bank."""
    module = importlib.import_module(f"{__name__}.{SUBJECTS[key][0]}")
    return module.generate(random.Random(f"{key}:{seed}"), target)
