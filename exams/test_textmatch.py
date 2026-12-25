from django.test import SimpleTestCase

from .textmatch import matches

SAME = [("Domino.", "domino"), ("  “DOMINO”! ", "domino"), ("ice-cream", "Ice cream"), ("icecream", "ice-cream"), ("The cell.", "cell"),
        ("x = 5.", "x=5"), ("x²", "x^2"), ("−3", "-3"), ("1,500", "1500"), ("2,50", "2.5"), ("U.S.A.", "USA"), ("?", "?"),
        ("don't", "do not"), ("colour", "color"), ("organisation", "organization"), ("salt & pepper", "salt and pepper"), ("five", "5"), ("twenty-one", "21"), ("first", "1st")]
DIFFERENT = [("5", "-5"), ("35", "3.5"), ("x2", "x^2"), ("5", "5!"), ("n", "n!"), ("31/2", "3 1/2"), ("(2,3)", "23"), ("f", "f'"), ("cat", "cats"), (",", "?")]


class TextMatchTests(SimpleTestCase):
    def test_same(self):
        for a, b in SAME:
            self.assertTrue(matches(a, [b]), (a, b))

    def test_different(self):
        for a, b in DIFFERENT:
            self.assertFalse(matches(a, [b]), (a, b))

    def test_lenient(self):
        for a, b in [("cats", "cat"), ("boxes", "box"), ("to evaporate", "evaporate"), ("photosynthsis", "photosynthesis")]:
            self.assertTrue(matches(a, [b], lenient=True), (a, b))
        for a, b in [("cat", "cut"), ("12345", "12346"), ("evaporation", "condensation")]:
            self.assertFalse(matches(a, [b], lenient=True), (a, b))

    def test_exact(self):
        self.assertFalse(matches("its", ["it's"], exact=True))
