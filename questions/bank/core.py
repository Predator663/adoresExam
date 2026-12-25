"""Building blocks shared by every subject. Pure Python, no Django."""
import math
import random
from fractions import Fraction

LETTERS = "abcd"
_SUP = str.maketrans("0123456789-+n()", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿ⁽⁾")
_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def sup(n):
    """x**n written with real superscript characters (safe everywhere, no HTML needed)."""
    return str(n).translate(_SUP)


def sub(n):
    return str(n).translate(_SUB)


def fmt(x, places=4):
    """A number the way a school book writes it: 12, -3, 0.25, 7/12 (Fractions stay fractions)."""
    if isinstance(x, Fraction):
        return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"
    if isinstance(x, int) or (isinstance(x, float) and abs(x - round(x)) < 1e-9):
        return str(int(round(x)))
    s = f"{x:.{places}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class Collector:
    """Gathers specs for one subject, refusing duplicates (same prompt = same question)."""

    def __init__(self, subject, target):
        self.subject, self.target, self.specs, self._seen = subject, target, [], set()

    @property
    def full(self):
        return len(self.specs) >= self.target

    def add(self, spec):
        if spec is None:
            return False
        key = " ".join(str(spec["prompt"]).lower().split())
        if key in self._seen:
            return False
        self._seen.add(key)
        spec["subject"] = self.subject
        self.specs.append(spec)
        return True


def _spec(form, topic, subtopic, diff, qtype, prompt, content, answer, expl, marks=1):
    return {"form": form, "topic": topic, "subtopic": subtopic, "difficulty": diff, "qtype": qtype, "prompt": prompt,
            "content": content, "answer": answer, "explanation": expl, "marks": marks}


def mcq(form, topic, subtopic, diff, prompt, correct, wrong, expl, rng):
    """One right option and three wrong ones, shuffled. Returns None if three different wrong options cannot be found."""
    correct = str(correct)
    seen, bad = {correct.strip().lower()}, []
    for w in wrong:
        w = str(w)
        if w.strip().lower() not in seen and w.strip():
            seen.add(w.strip().lower())
            bad.append(w)
    if len(bad) < 3:
        return None
    opts = [correct] + bad[:3]
    rng.shuffle(opts)
    ids = list(LETTERS)
    return _spec(form, topic, subtopic, diff, "mcq_single", prompt,
                 {"options": [{"id": i, "text": t} for i, t in zip(ids, opts)]}, {"correct": ids[opts.index(correct)]}, expl)


def tf(form, topic, subtopic, diff, statement, truth, expl):
    return _spec(form, topic, subtopic, diff, "true_false", statement, {}, {"correct": bool(truth)}, expl)


def fill_num(form, topic, subtopic, diff, prompt, value, expl, tol=0.0, unit="", hint=""):
    return _spec(form, topic, subtopic, diff, "fill_blank", prompt,
                 {"unit": unit, "hint": hint, "input": "number", "width": "short"},
                 {"accepted": [fmt(value)], "numeric": {"value": float(value), "tolerance": float(tol)}}, expl)


def fill_text(form, topic, subtopic, diff, prompt, accepted, expl, hint=""):
    return _spec(form, topic, subtopic, diff, "fill_blank", prompt, {"hint": hint, "width": "medium"},
                 {"accepted": list(accepted), "numeric": None, "ignore_punct": True}, expl)


def matching(form, topic, subtopic, diff, prompt, pairs, expl, rng, left_title="", right_title=""):
    """pairs = [(left text, right text), ...] with different right texts. The right column is shuffled by the app."""
    rights = [r for _, r in pairs]
    if len(set(x.lower() for x in rights)) != len(rights):
        return None
    left = [{"id": f"l{i}", "text": l} for i, (l, _) in enumerate(pairs, 1)]
    order = list(range(len(pairs)))
    rng.shuffle(order)
    right = [{"id": f"r{j + 1}", "text": pairs[k][1]} for j, k in enumerate(order)]
    rid = {pairs[k][1]: f"r{j + 1}" for j, k in enumerate(order)}
    ans = {f"l{i}": rid[r] for i, (_, r) in enumerate(pairs, 1)}
    return _spec(form, topic, subtopic, diff, "matching", prompt,
                 {"left": left, "right": right, "layout": {"left_style": "number", "right_style": "LETTER", "left_title": left_title,
                                                           "right_title": right_title, "shuffle_right": False, "unique": True}},
                 {"pairs": ans, "partial": "per_pair"}, expl)


def ordering(form, topic, subtopic, diff, prompt, items_in_order, expl):
    return _spec(form, topic, subtopic, diff, "ordering", prompt,
                 {"items": [{"id": f"i{k}", "text": t} for k, t in enumerate(items_in_order, 1)]}, {}, expl)


# ------------------------------------------------------------------------------------------------ numbers

def near(c, rng, integer=None):
    """Believable wrong numbers around the right one: off by a little, doubled, halved, sign flipped, a decimal slip."""
    isint = integer if integer is not None else (float(c) == int(c))
    cf = float(c)
    mag = max(abs(cf), 1.0)
    step = 10 ** max(0, int(math.floor(math.log10(mag))) - 1) if isint else 10 ** (int(math.floor(math.log10(mag))) - 1)
    cand = [cf + step, cf - step, cf + 2 * step, cf - 2 * step, cf * 2, cf / 2, -cf, cf + 10 * step, cf - 10 * step, cf * 10, cf / 10, cf + 3 * step]
    out, seen = [], {round(cf, 6)}
    rng.shuffle(cand)
    for x in cand:
        if isint and abs(x - round(x)) > 1e-9:
            continue
        if cf > 0 and x <= 0 and rng.random() < 0.8:
            continue
        r = round(x, 6)
        if r in seen:
            continue
        seen.add(r)
        out.append(x)
    return out


def numq(rng, form, topic, subtopic, diff, prompt, ans, expl, wrong=None, unit="", tol=0.0, plain=True, tf_prompt=None):
    """A calculation question. ans is the computed number (int, float or Fraction). The kind is chosen at random:
    multiple choice (most), typed number (when the answer is a plain number) or true/false ("A student gets X. Is that right?")."""
    if plain and isinstance(ans, Fraction) and ans.denominator != 1:  # a decimal answer: exact when it ends, else to 2 decimal places
        d = ans.denominator
        while d % 2 == 0:
            d //= 2
        while d % 5 == 0:
            d //= 5
        if d == 1:
            ans = float(ans)
        else:
            ans, tol = round(float(ans), 2), max(tol, 0.01)
            prompt += " Give your answer correct to 2 decimal places."
            tf_prompt = (tf_prompt + " Give your answer correct to 2 decimal places.") if tf_prompt else None
    isfrac = isinstance(ans, Fraction) and ans.denominator != 1
    val = float(ans)
    sep = "" if unit[:1] in ("%", "°") else " "
    shown = fmt(ans) + (f"{sep}{unit}" if unit else "")
    if wrong is None:
        wrong = [fmt(Fraction(w).limit_denominator(100)) if isfrac else fmt(w) for w in near(val, rng, integer=not isfrac and val == int(val))]
    wrong = [str(w) + (f"{sep}{unit}" if unit and not str(w).endswith(unit) else "") for w in wrong]
    r = rng.random()
    if plain and not isfrac and r < 0.22:
        return fill_num(form, topic, subtopic, diff, prompt, val, expl, tol=tol, unit=unit)
    if r < 0.34:
        truth = rng.random() < 0.5
        claim = shown if truth else wrong[0] if wrong else None
        if claim is None:
            return None
        return tf(form, topic, subtopic, diff, f"{tf_prompt or prompt} Is {claim} the correct answer?", truth, expl)
    return mcq(form, topic, subtopic, diff, prompt, shown, wrong, expl, rng)


# ------------------------------------------------------------------------------------------------ facts

def pair_facts(rng, form, topic, subtopic, diff, items, fwd, rev=None, fill=False, tf_true=None, tf_false=None, expl=None, matching_prompt=None,
               matching_sets=4, left_title="", right_title=""):
    """Question families from a table of (key, value) rows that are ONE-TO-ONE (each value belongs to exactly one key).
    fwd/rev are templates with {k} and {v}. Every wrong option is a real value from another row."""
    out = []
    keys = [k for k, _ in items]
    vals = [v for _, v in items]
    for k, v in items:
        others_v = [x for x in vals if x != v]
        others_k = [x for x in keys if x != k]
        ex = (expl or "{k}: {v}.").format(k=k, v=v)
        rng.shuffle(others_v)
        rng.shuffle(others_k)
        out.append(mcq(form, topic, subtopic, diff, fwd.format(k=k), v, others_v[:3], ex, rng))
        if rev:
            out.append(mcq(form, topic, subtopic, diff, rev.format(v=v), k, others_k[:3], ex, rng))
        if tf_true:
            out.append(tf(form, topic, subtopic, diff, tf_true.format(k=k, v=v), True, ex))
            if tf_false and others_v:
                out.append(tf(form, topic, subtopic, diff, tf_true.format(k=k, v=others_v[0]), False, ex))
        if fill and len(v) <= 40:
            acc = [v]
            if " (" in v and v.endswith(")"):  # "newton (N)": the name alone or the symbol alone is also right
                acc += [v.split(" (")[0], v[v.index("(") + 1:-1]]
            out.append(fill_text(form, topic, subtopic, diff, fwd.format(k=k) + " (type your answer)", acc, ex))
    if matching_prompt and len(items) >= 5:
        for _ in range(matching_sets):
            pick = rng.sample(items, 5)
            out.append(matching(form, topic, subtopic, diff, matching_prompt, pick, "Match each item with its pair.", rng, left_title, right_title))
    return [x for x in out if x]


def sentence_facts(rng, form, topic, subtopic, diff, noun, items, matching_sets=3):
    """Items are (S, P): "S P." is a TRUE sentence and P is true of that S only (the table is written so no two rows share a predicate).
    Makes: complete-the-sentence, which-one-does-this, true, and false versions."""
    out = []
    subs = [s for s, _ in items]
    preds = [p for _, p in items]
    for s, p in items:
        ex = f"{s[0].upper() + s[1:]} {p}."
        ps = [x for x in preds if x != p]
        ss = [x for x in subs if x != s]
        rng.shuffle(ps)
        rng.shuffle(ss)
        out.append(mcq(form, topic, subtopic, diff, f"Complete the sentence correctly: {s[0].upper() + s[1:]} ____.", p, ps[:3], ex, rng))
        out.append(mcq(form, topic, subtopic, diff, f"Which {noun} {p}?", s, ss[:3], ex, rng))
        out.append(tf(form, topic, subtopic, diff, ex, True, ex))
        out.append(tf(form, topic, subtopic, diff, f"{s[0].upper() + s[1:]} {ps[0]}.", False, ex))
    if len(items) >= 5:
        for _ in range(matching_sets):
            pick = rng.sample(items, 5)
            out.append(matching(form, topic, subtopic, diff, f"Match each {noun} with what it does or is.", pick, "Match each pair.", rng))
    return [x for x in out if x]


def order_facts(form, topic, subtopic, diff, prompt, seq, expl):
    return ordering(form, topic, subtopic, diff, prompt, seq, expl)
