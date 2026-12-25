"""Maths answers: fractions and units, equivalent algebra, rounding. Mirrored in frontend/lib/mathmatch.ts: change both together."""
import re
from decimal import ROUND_HALF_UP, Decimal

from .textmatch import _base

FORMS = ("", "any", "factorised", "expanded")
_POINTS = (1.3, 2.7, 0.6, 3.1, 1.9, 0.45, 2.2, 1.1, 3.7, 0.85, 2.9)


def strip_unit(s, unit):
    """"5 cm" -> "5" when the question's unit is cm. Another unit is left in place, so it stays wrong."""
    s = str(s).strip()
    return re.sub(r"(?<=[\d)])\s*" + re.escape(unit) + r"\.?$", "", s, flags=re.I) if unit else s


def number(s, unit=""):
    t = strip_unit(s, unit).replace("\u2212", "-").strip().rstrip(".")
    m = re.match(r"(-)?(?:(\d+)\s+)?(\d+)\s*/\s*(\d+)$", t)
    if m:
        if not int(m[4]):
            return None
        return (-1 if m[1] else 1) * (int(m[2] or 0) + int(m[3]) / int(m[4]))
    t = t.replace(" ", "")
    t = t.replace(",", ".") if t.count(",") == 1 and not re.search(r",\d{3}(?!\d)", t) else t.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return None


def rounded_score(value, exact, rule):
    """1 for the correctly rounded number, 0.5 (if allowed) for a correct but unrounded one, else 0."""
    def rnd(x):
        d = Decimal(repr(float(x)))
        places = rule["n"] if rule["by"] == "dp" else rule["n"] - 1 - (d.adjusted() if d else 0)
        return float(d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))
    target = rnd(exact)
    close = lambda a, b: abs(a - b) <= 1e-9 * max(1, abs(b))
    if close(value, target):
        return 1.0
    return 0.5 if rule.get("half") and close(rnd(value), target) and abs(value - exact) < abs(target - exact) else 0.0


def _parse(text):
    """A function of the variable values, or ValueError. No eval: only numbers, letters, + - * / ^ and brackets."""
    tokens = re.findall(r"\d+(?:\.\d+)?|\.\d+|\S", text)
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else ""

    def take():
        nonlocal pos
        pos += 1
        return tokens[pos - 1]

    def expr():
        f = term()
        while peek() in ("+", "-"):
            op, a, b = take(), f, term()
            f = (lambda e, a=a, b=b: a(e) + b(e)) if op == "+" else (lambda e, a=a, b=b: a(e) - b(e))
        return f

    def term():
        f = unary()
        while peek() in ("*", "/", "(") or peek().isalpha():
            op = take() if peek() in ("*", "/") else "*"
            a, b = f, unary()
            f = (lambda e, a=a, b=b: a(e) * b(e)) if op == "*" else (lambda e, a=a, b=b: a(e) / b(e))
        return f

    def unary():
        if peek() == "-":
            take()
            a = unary()
            return lambda e: -a(e)
        a = atom()
        if peek() != "^":
            return a
        take()
        b = unary()

        def power(e):
            x, y = a(e), b(e)
            if abs(y) > 12:
                raise ArithmeticError
            r = x ** y
            if isinstance(r, complex):
                raise ArithmeticError
            return r
        return power

    def atom():
        t = take() if peek() else ""
        if t == "(":
            f = expr()
            if peek() != ")":
                raise ValueError
            take()
            return f
        if t[:1].isdigit() or t[:1] == ".":
            v = float(t)
            return lambda e: v
        if len(t) == 1 and t.isascii() and t.isalpha():
            return lambda e: e[t]
        raise ValueError

    f = expr()
    if pos != len(tokens):
        raise ValueError
    return f


def _shape(s):
    """(top-level terms, top-level factors, brackets, highest power inside a bracket)"""
    depth, terms, factors = 0, 1, 0
    for i, c in enumerate(s):
        if c == "(":
            factors += depth == 0 and s[i - 1:i] != "^"
            depth += 1
        elif c == ")":
            depth -= 1
        elif depth == 0:
            if c in "+-" and i and s[i - 1] not in "*/^(+-":
                terms += 1
            elif (c.isalnum() and s[i - 1:i] != "^" and not (c.isdigit() and s[i - 1:i].isdigit())) and s[i:] != "1":
                factors += 1
    inside = " ".join(re.findall(r"\(([^()]*)\)", s))
    return terms, factors, s.count("("), max([int(p) for p in re.findall(r"\^(\d+)", inside)] or [1])


def _clean(s):
    return _base(s, True).replace("**", "^").replace(" ", "").rstrip(".")


def same_algebra(given, accepted, form="any"):
    g, a = _clean(given), _clean(accepted)
    if "=" in g or "=" in a:  # "y = 2x + 1": same left side, equivalent right side
        (gl, _, g), (al, _, a) = g.rpartition("="), a.rpartition("=")
        if gl and gl != al:
            return False
    if len(g) > 80 or re.search(r"[A-Za-z]{4}", g):
        return False
    try:
        fg, fa = _parse(g), _parse(a)
    except (ValueError, RecursionError):
        return False
    names, tested = set(re.findall(r"[A-Za-z]", g + a)), 0
    for i in range(8):
        env = {v: _POINTS[(i * 7 + ord(v)) % len(_POINTS)] for v in names}
        try:
            x, y = fg(env), fa(env)
        except ArithmeticError:
            continue
        if abs(x - y) > 1e-8 * max(1, abs(x), abs(y)):
            return False
        tested += 1
    if tested < 3:
        return False
    (gt, gf, gb, gp), (at, af, ab, ap) = _shape(g), _shape(a)
    if form == "expanded":
        return gb == 0 and gt <= at
    if form == "factorised":
        return gt == 1 and gb >= 1 and gf >= af and gp <= ap
    return True
