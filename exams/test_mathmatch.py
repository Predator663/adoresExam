from django.test import SimpleTestCase

from .marking import fraction_correct
from .mathmatch import number, rounded_score, same_algebra


class MathMatchTests(SimpleTestCase):
    def test_numbers(self):
        for text, value, unit in [("1/2", 0.5, ""), ("3 1/2", 3.5, ""), ("5 cm", 5, "cm"), ("2,5", 2.5, ""), ("1,500", 1500, "")]:
            self.assertEqual(number(text, unit), value, text)
        self.assertIsNone(number("5 m", "cm"))

    def test_algebra(self):
        for g, a, form in [("4+2x", "2x+4", "any"), ("2(x+2)", "2x+4", "any"), ("2(x+2)", "2(x+2)", "factorised"),
                           ("(x+1)(x-1)", "(x-1)(x+1)", "factorised"), ("4+2x", "2x+4", "expanded")]:
            self.assertTrue(same_algebra(g, a, form), (g, a, form))
        for g, a, form in [("2x+5", "2x+4", "any"), ("2x+4", "2(x+2)", "factorised"), ("(2x+4)", "2(x+2)", "factorised"),
                           ("2(x+2)", "2x+4", "expanded"), ("x^2+2x+1", "(x+1)^2", "factorised")]:
            self.assertFalse(same_algebra(g, a, form), (g, a, form))

    def test_rounding(self):
        rule = {"by": "dp", "n": 2, "half": True}
        self.assertEqual([rounded_score(v, 3.14159, rule) for v in (3.14, 3.1416, 3.139, 3.2)], [1, 0.5, 0, 0])
        self.assertEqual(rounded_score(1230, 1234.5, {"by": "sf", "n": 3}), 1)

    def test_marking(self):
        p = {"qtype": "fill_blank", "content": {"unit": "cm"}, "answer": {"accepted": [], "numeric": {"value": 0.5, "tolerance": 0}}}
        self.assertEqual(fraction_correct(p, "1/2 cm"), 1.0)
