"""Exam self-test: an administrator's "does this exam mark correctly?" check.

The system sits the exam itself, as several dummy students, using the SAME code real students use (start_attempt, submit_answer,
finalize_attempt, public_question). Each dummy student follows a script (all correct, all wrong, half right, typed answers with
awkward spacing and capitals, partly right matching, nothing answered, an early submit...). When the attempt is marked, the score,
percent, grade and topic totals the system produced are compared with an INDEPENDENT calculation written below (it does not call
exams.marking or core.grading), so a bug in the marking code cannot hide itself.

Nothing is kept: the copy of the exam, the dummy students, their attempts and results are created inside a database transaction
that is always rolled back. Real exams, results, rankings, XP and reports are never touched.

  python manage.py exam_selftest --exam 12            (inside one school)
  python manage.py for_each_school exam_selftest --upcoming
It also checks the answer key itself (missing or duplicate options, answers that do not exist...) and that no student screen carries the answer.
"""
import copy
import json
import random
import re
import time
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from academics.models import SchoolClass
from accounts.models import User
from accounts.permissions import IsAdminRole
from core.models import SchoolSettings, audit

from . import services
from .models import Answer, Attempt, Exam, ExamQuestion
from .presenters import public_question
from .services import ExamError

SCENARIOS = [
    ("all_correct", "Every answer correct"),
    ("all_wrong", "Every answer wrong"),
    ("none", "Nothing answered, submitted straight away"),
    ("half", "About half right, chosen at random"),
    ("almost", "Almost right (one pair, blank, option or item wrong)"),
    ("messy", "Correct answers typed with extra spaces and capitals"),
    ("early", "First half answered, then submitted early"),
]


class _Rollback(Exception):
    pass


# ============================================================================================ the independent calculation
def _clean(text, case_sensitive, ignore_punct):
    t = str(text).replace("−", "-")
    if ignore_punct:
        t = "".join(ch for ch in t if ch not in ".,;:!?'\"’‘“”-–—()[]{}")
    t = re.sub(r"\s+", " ", t).strip()
    return t if case_sensitive else t.lower()


def _number(text):
    t = str(text).replace("−", "-").replace(" ", "").strip()
    if t.count(",") == 1 and not re.search(r",\d{3}(?!\d)", t):
        t = t.replace(",", ".")
    else:
        t = t.replace(",", "")
    return float(t) if re.fullmatch(r"[+-]?(\d+\.?\d*|\.\d+)", t) else None


def expected_fraction(p, resp, partial):
    """How right `resp` is, from 0 to 1, according to the written marking rules (not the production code)."""
    ans, kind = p["answer"], p["qtype"]
    if resp is None:
        return 0.0
    if kind == "mcq_single":
        return float(resp == ans["correct"])
    if kind == "mcq_multi":
        if not isinstance(resp, list):
            return 0.0
        right, wrong = len(set(resp) & set(ans["correct"])), len(set(resp) - set(ans["correct"]))
        if set(resp) == set(ans["correct"]):
            return 1.0
        return max(0.0, (right - wrong) / len(ans["correct"])) if partial else 0.0
    if kind == "true_false":
        return float(isinstance(resp, bool) and resp == ans["correct"])
    if kind == "matching":
        if not isinstance(resp, dict):
            return 0.0
        n = sum(1 for left, right in ans["pairs"].items() if resp.get(left) == right)
        if n == len(ans["pairs"]):
            return 1.0
        use_partial = {"per_pair": True, "all": False}.get(ans.get("partial"), partial)
        return n / len(ans["pairs"]) if use_partial else 0.0
    if kind == "fill_blank":
        cs, ip = bool(ans.get("case_sensitive")), bool(ans.get("ignore_punct"))
        if _clean(resp, cs, ip) in [_clean(a, cs, ip) for a in ans.get("accepted", [])]:
            return 1.0
        num = ans.get("numeric")
        got = _number(resp)
        return float(bool(num) and got is not None and abs(got - num["value"]) <= num["tolerance"] + 1e-9)
    if kind == "fill_multi":
        if not isinstance(resp, dict):
            return 0.0
        content = p.get("content") or {}
        words = {w["id"]: w["text"] for w in content.get("bank") or []}
        cs, ip = bool(ans.get("case_sensitive")), bool(ans.get("ignore_punct"))
        blanks = ans.get("blanks") or {}
        n = 0
        for bid, spec in blanks.items():
            given = resp.get(bid)
            if given in (None, ""):
                continue
            if content.get("mode") == "bank":
                given = words.get(given, given)
            n += _clean(given, cs, ip) in [_clean(a, cs, ip) for a in spec.get("accepted", [])]
        if blanks and n == len(blanks):
            return 1.0
        use_partial = {"per_blank": True, "all": False}.get(ans.get("partial"), partial)
        return n / len(blanks) if blanks and use_partial else 0.0
    if kind == "ordering":
        if not isinstance(resp, list):
            return 0.0
        key = ans["order"]
        if resp == key:
            return 1.0
        return sum(1 for a, b in zip(resp, key) if a == b) / len(key) if partial else 0.0
    return 0.0


def expected_marks(p, resp, exam):
    """Marks for one answer. Unanswered = 0, never negative."""
    if resp is None:
        return 0.0
    f = expected_fraction(p, resp, exam["partial"])
    if f > 0:
        return round(p["marks"] * f, 2)
    return round(-p["marks"] * exam["neg_fraction"], 2) if exam["negative"] else 0.0


def expected_grade(percent, scale):
    mark = int(Decimal(str(round(percent, 4))).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    mark = min(100, max(0, mark))
    for g in scale["grades"]:
        if g["min"] <= mark <= g["max"]:
            return g["grade"], g["points"]
    return scale["grades"][-1]["grade"], scale["grades"][-1]["points"]


# ============================================================================================ the robot's answers
def _right(p, messy=False):
    """A fully correct response for this question (None if it cannot be built)."""
    a, k, c = p["answer"], p["qtype"], p.get("content") or {}
    if k in ("mcq_single",):
        return a["correct"]
    if k == "mcq_multi":
        return list(a["correct"])
    if k == "true_false":
        return a["correct"]
    if k == "matching":
        return dict(a["pairs"])
    if k == "fill_blank":
        acc = [x for x in a.get("accepted", []) if str(x).strip()]
        if acc:
            t = str(acc[0])
            return f"  {t.upper()}  " if messy and not a.get("case_sensitive") else t
        n = a.get("numeric")
        if n:
            return f" {n['value']:g} " if messy else f"{n['value']:g}"
    if k == "fill_multi":
        words = {w["text"]: w["id"] for w in c.get("bank") or []}
        out = {}
        for bid, spec in (a.get("blanks") or {}).items():
            t = str(spec["accepted"][0])
            out[bid] = words.get(t, t) if c.get("mode") == "bank" else (f" {t.upper()} " if messy and not a.get("case_sensitive") else t)
        return out
    if k == "ordering":
        return list(a["order"])
    return None


def _wrong(p, rnd):
    a, k, c = p["answer"], p["qtype"], p.get("content") or {}
    if k == "mcq_single":
        others = [o["id"] for o in c["options"] if o["id"] != a["correct"]]
        return rnd.choice(others) if others else None
    if k == "mcq_multi":
        ids = [o["id"] for o in c["options"]]
        wrong = [i for i in ids if i not in a["correct"]]
        return [rnd.choice(wrong)] if wrong else None
    if k == "true_false":
        return not a["correct"]
    if k == "matching":
        rights = list(a["pairs"].values())
        if len(set(rights)) < 2:
            return None
        lefts = list(a["pairs"])
        return {l: rights[(i + 1) % len(rights)] for i, l in enumerate(lefts)}
    if k == "fill_blank":
        return "zz-wrong-answer-zz"
    if k == "fill_multi":
        words = c.get("bank") or []
        if c.get("mode") == "bank" and words:
            return {bid: words[0]["id"] if all(words[0]["text"] != x for x in spec["accepted"]) else words[-1]["id"] for bid, spec in (a.get("blanks") or {}).items()}
        return {bid: "zz-wrong-zz" for bid in (a.get("blanks") or {})}
    if k == "ordering":
        order = list(a["order"])
        return order[::-1] if len(order) > 1 and order[::-1] != order else None
    return None


def _almost(p, rnd):
    """One part wrong. Where a question has no parts (one answer), a coin toss between right and wrong."""
    a, k, c = p["answer"], p["qtype"], p.get("content") or {}
    if k == "mcq_multi" and len(a["correct"]) > 1:
        return list(a["correct"])[:-1]
    if k == "matching" and len(a["pairs"]) > 1:
        out = dict(a["pairs"])
        lefts = list(out)
        out[lefts[0]], out[lefts[1]] = out[lefts[1]], out[lefts[0]]
        return out
    if k == "fill_multi" and len(a.get("blanks") or {}) > 1:
        out = _right(p)
        first = next(iter(out))
        out[first] = "zz-wrong-zz" if c.get("mode") != "bank" else out[first]
        return out
    if k == "ordering" and len(a["order"]) > 2:
        order = list(a["order"])
        order[0], order[1] = order[1], order[0]
        return order
    return _right(p) if rnd.random() < .5 else _wrong(p, rnd)


def _show(resp, limit=70):
    if resp is None:
        return "(no answer)"
    s = json.dumps(resp, ensure_ascii=False)
    return s if len(s) <= limit else s[:limit - 1] + "…"


# ============================================================================================ one dummy student's sitting
def _sit(exam, cls, script, rnd, number, now):
    student = User.objects.create(username=f"selftest-{number}-{rnd.randrange(10**9)}", role=User.Role.STUDENT, school_class=cls, first_name="Self", last_name=f"Test {number}",
                                  is_active=True)
    student.set_unusable_password()
    student.save(update_fields=["password"])
    attempt = services.start_attempt(exam, student, now=now)
    questions = {eq.pk: eq for eq in exam.questions.all()}
    order = list(attempt.order)
    given = {}
    leaks = []
    stop_after = len(order) // 2 if script == "early" else None
    for i, qid in enumerate(order):
        eq = questions[qid]
        shown = public_question(eq, attempt.seed, exam.shuffle_options)
        leaks += _leaks(eq, shown)
        p = eq.payload
        if script == "none":
            break
        if stop_after is not None and i >= stop_after:
            break
        resp = {"all_correct": lambda: _right(p), "all_wrong": lambda: _wrong(p, rnd), "half": lambda: _right(p) if rnd.random() < .5 else _wrong(p, rnd),
                "almost": lambda: _almost(p, rnd), "messy": lambda: _right(p, messy=True), "early": lambda: _right(p)}[script]()
        if resp in (None, "", [], {}):  # the robot has no way to answer this one: leave it, like a student who skips
            if exam.allow_skip:
                services.submit_answer(attempt.pk, student, qid, None, skip=True, now=now)
            else:
                break  # a student cannot move on without answering when skipping is off, so the sitting ends here (an early submit)
        else:
            services.submit_answer(attempt.pk, student, qid, resp, now=now)
            given[qid] = resp
    services.finalize_attempt(attempt.pk, now)
    attempt = Attempt.objects.get(pk=attempt.pk)
    return student, attempt, given, leaks


def _leaks(eq, shown):
    """The student's screen must not carry the answer or the explanation."""
    found = []
    blob = json.dumps(shown, ensure_ascii=False).lower()
    p = eq.payload
    if any(k in shown for k in ("answer", "explanation", "correct")):
        found.append("the screen data has an answer field")
    if p.get("explanation") and len(p["explanation"]) > 25 and p["explanation"].lower() in blob:
        found.append("the explanation is on the student's screen")
    if '"correct"' in blob or '"pairs"' in blob or '"accepted"' in blob:
        found.append("the answer key words appear in the screen data")
    if p["qtype"] == "ordering":
        shown_ids = [i["id"] for i in shown["content"]["items"]]
        if len(shown_ids) > 1 and shown_ids == p["answer"]["order"]:
            found.append("the ordering items arrive already in the right order")
    return found


# ============================================================================================ the answer-key audit
def audit_key(questions):
    """Problems in the exam's own answer key. Each item: {level: error|warn, number, text}."""
    out = []
    seen = {}
    for n, eq in enumerate(questions, 1):
        if eq.voided:
            continue
        p = eq.payload
        a, c, k = p.get("answer") or {}, p.get("content") or {}, p["qtype"]
        add = lambda level, text: out.append({"level": level, "number": n, "text": text})
        if not str(p.get("prompt", "")).strip():
            add("error", "The question has no text.")
        if not p.get("marks") or p["marks"] <= 0:
            add("error", "The marks are zero or missing.")
        key = re.sub(r"\s+", " ", str(p.get("prompt", "")).strip().lower())
        if key in seen:
            add("warn", f"Same wording as question {seen[key]}.")
        seen.setdefault(key, n)
        if not str(p.get("explanation", "")).strip():
            add("warn", "No explanation for the review.")
        if k in ("mcq_single", "mcq_multi"):
            opts = c.get("options") or []
            ids = [o["id"] for o in opts]
            texts = [re.sub(r"\s+", " ", str(o.get("text", "")).strip().lower()) for o in opts]
            if len(opts) < 2:
                add("error", "Fewer than two options.")
            if len(set(texts)) != len(texts):
                add("error", "Two options have the same text, so the question cannot be answered fairly.")
            if "" in texts:
                add("error", "An option is empty.")
            want = [a.get("correct")] if k == "mcq_single" else (a.get("correct") or [])
            if not want or any(w not in ids for w in want):
                add("error", "The marked correct answer is not one of the options.")
            if k == "mcq_multi" and want and len(set(want)) == len(ids):
                add("warn", "Every option is marked correct.")
        elif k == "true_false":
            if not isinstance(a.get("correct"), bool):
                add("error", "True or false is not set.")
        elif k == "matching":
            lids, rids = {x["id"] for x in c.get("left", [])}, {x["id"] for x in c.get("right", [])}
            pairs = a.get("pairs") or {}
            if set(pairs) != lids:
                add("error", "Not every item on the left has a matching answer.")
            if any(v not in rids for v in pairs.values()):
                add("error", "A pair points to an item that does not exist.")
            if c.get("layout", {}).get("unique") and len(set(pairs.values())) != len(pairs):
                add("error", "Two left items share one right answer, but the layout says each right item is used once.")
        elif k == "fill_blank":
            acc = [x for x in a.get("accepted", []) if str(x).strip()]
            num = a.get("numeric")
            if not acc and not num:
                add("error", "No accepted answer is set.")
            if num and num.get("tolerance", 0) < 0:
                add("error", "The tolerance is negative.")
            if num and num.get("tolerance", 0) > abs(num.get("value", 0)) * .5 and num.get("value"):
                add("warn", "The tolerance is more than half of the answer, so many wrong numbers will be accepted.")
        elif k == "fill_multi":
            blanks = a.get("blanks") or {}
            if not blanks:
                add("error", "No blanks have an answer.")
            if any(not [x for x in b.get("accepted", []) if str(x).strip()] for b in blanks.values()):
                add("error", "A blank has no accepted answer.")
        elif k == "ordering":
            items = [i["id"] for i in c.get("items", [])]
            if sorted(items) != sorted(a.get("order") or []):
                add("error", "The correct order does not match the items.")
            if len(items) < 2:
                add("error", "Fewer than two items to order.")
    return out


# ============================================================================================ the run

def _make_clone(exam, source_questions, seed):
    """Inside the transaction: a throwaway class and a live copy of the exam (the paper exactly as students get it now, corrections and voided questions included)."""
    now = timezone.now()
    cls = SchoolClass.objects.create(name="SELFTEST", stream=f"t{seed}", form_level=1)
    clone = Exam.objects.create(
        title=f"[SELF-TEST] {exam.title}"[:200], subject=exam.subject, start_at=now - timedelta(minutes=5), end_at=now + timedelta(hours=4),
        duration_minutes=max(exam.duration_minutes, 30), pass_mark_percent=exam.pass_mark_percent, shuffle_questions=exam.shuffle_questions,
        shuffle_options=exam.shuffle_options, allow_skip=exam.allow_skip, partial_marks=exam.partial_marks, negative_marking=exam.negative_marking,
        negative_fraction=exam.negative_fraction, late_entry_minutes=240, status=Exam.LIVE)
    clone.classes.add(cls)
    for eq in source_questions:
        ExamQuestion.objects.create(exam=clone, position=eq.position, source=None, payload=copy.deepcopy(eq.payload), voided=eq.voided, void_reason=eq.void_reason)
    return clone, cls, {"partial": clone.partial_marks, "negative": clone.negative_marking, "neg_fraction": clone.negative_fraction}


def _compare(clone, attempt, given, scale, pass_mark, settings_):
    """Marked result against the independent calculation. `given` maps clone question id -> the response sent.
    Returns (rows, mismatches, expected score, expected percent, result)."""
    result = attempt.result
    answers = {a.exam_question_id: a for a in attempt.answers.all()}
    rows, mism = [], []
    exp_total = exp_score = 0.0
    exp_topics = {}
    for n, eq in enumerate(clone.questions.order_by("position", "pk"), 1):
        if eq.voided:
            continue
        p = eq.payload
        resp = given.get(eq.pk)
        want = expected_marks(p, resp, settings_)
        got = (answers[eq.pk].marks_awarded if eq.pk in answers else 0.0) or 0.0
        exp_total += p["marks"]
        exp_score += want
        t = exp_topics.setdefault(p.get("topic") or "General", [0.0, 0.0])
        t[0] += max(want, 0.0)
        t[1] += p["marks"]
        ok = abs(want - got) < 0.005
        rows.append({"number": n, "pk": eq.pk, "type": p["qtype"], "given": _show(resp), "expected": want, "awarded": got, "ok": ok})
        if not ok:
            mism.append(f"Question {n} ({p['qtype']}): expected {want} marks, system gave {got}. Answer given: {_show(resp, 120)}")
    exp_score, exp_total = max(0.0, round(exp_score, 2)), round(exp_total, 2)
    exp_pct = round(exp_score / exp_total * 100, 2) if exp_total else 0.0
    grade, points = expected_grade(exp_pct, scale)
    checks = [("score", exp_score, result.score), ("total marks", exp_total, result.total), ("percent", exp_pct, result.percent), ("grade", grade, result.grade),
              ("grade points", points, result.points), ("pass / fail", exp_pct >= pass_mark, result.passed)]
    for name, want, got in checks:
        if (abs(want - got) > 0.005) if isinstance(want, float) and isinstance(got, (int, float)) else want != got:
            mism.append(f"The {name} is wrong: expected {want}, the system gave {got}.")
    for topic, (e, pss) in exp_topics.items():
        g = (result.topic_stats or {}).get(topic)
        if not g or abs(g[0] - e) > 0.005 or abs(g[1] - pss) > 0.005:
            mism.append(f"Topic '{topic}': expected {round(e, 2)} of {round(pss, 2)}, the system has {g}.")
    return rows, mism, exp_score, exp_pct, result

def run_selftest(exam, scenarios=None, seed=None):
    """Sit `exam` as dummy students and compare. Nothing is saved. Returns a report dict."""
    seed = seed if seed is not None else random.SystemRandom().randrange(1, 10**6)
    wanted = [s for s in SCENARIOS if not scenarios or s[0] in scenarios]
    t0 = time.time()
    source_questions = list(exam.questions.order_by("position", "pk"))
    report = {"exam": {"id": exam.pk, "title": exam.title, "subject": exam.subject.name, "status": exam.status,
                       "questions": sum(1 for q in source_questions if not q.voided), "voided": sum(1 for q in source_questions if q.voided),
                       "total_marks": round(sum(q.payload["marks"] for q in source_questions if not q.voided), 2),
                       "partial": exam.partial_marks, "negative": exam.negative_marking, "shuffle": exam.shuffle_questions or exam.shuffle_options},
              "seed": seed, "key_audit": audit_key(source_questions), "scenarios": [], "problems": []}
    scale = SchoolSettings.load().grade_scale
    if not [q for q in source_questions if not q.voided]:
        report["problems"].append("The exam has no questions.")
        report.update(ok=False, seconds=round(time.time() - t0, 2))
        return report
    try:
        with transaction.atomic():
            now = timezone.now()
            clone, cls, settings_ = _make_clone(exam, source_questions, seed)
            for number, (key, label) in enumerate(wanted, 1):
                rnd = random.Random(f"{seed}:{key}")
                started = time.time()
                sc = {"key": key, "label": label, "rows": [], "mismatches": [], "ok": True}
                try:
                    student, attempt, given, leaks = _sit(clone, cls, key, rnd, number, now)
                except ExamError as e:
                    sc.update(ok=False, error=f"The exam would not run: {e.message}")
                    report["scenarios"].append(sc)
                    continue
                rows, mism, exp_score, exp_pct, result = _compare(clone, attempt, given, scale, exam.pass_mark_percent, settings_)
                sc["rows"], sc["mismatches"] = rows, mism
                for l in sorted(set(leaks)):
                    sc["mismatches"].append(f"Privacy: {l}.")
                if key == "all_correct" and not any(q.voided for q in source_questions) and exp_pct != 100:
                    sc["mismatches"].append("Every answer was the key's own answer but the score is not 100%. The key or an option list is faulty.")
                if key == "none" and result.score != 0:
                    sc["mismatches"].append("Nothing was answered but the score is above 0.")
                # a second submit, and an answer after submitting, must change nothing
                before = (result.score, result.percent)
                services.finalize_attempt(attempt.pk, now)
                try:
                    some = next(iter(clone.questions.filter(voided=False).values_list("pk", flat=True)))
                    services.submit_answer(attempt.pk, student, some, "x", now=now)
                    sc["mismatches"].append("An answer was accepted after the exam was submitted.")
                except ExamError:
                    pass
                again = Attempt.objects.get(pk=attempt.pk).result
                if (again.score, again.percent) != before:
                    sc["mismatches"].append("Submitting twice changed the result.")
                sc.update(score=result.score, total=result.total, percent=result.percent, grade=result.grade, points=result.points, passed=result.passed,
                          expected_score=exp_score, expected_percent=exp_pct, seconds=round(time.time() - started, 2))
                sc["ok"] = not sc["mismatches"]
                report["scenarios"].append(sc)
            raise _Rollback()
    except _Rollback:
        pass
    report["problems"] += [f"{s['label']}: {m}" for s in report["scenarios"] for m in s["mismatches"][:5]]
    report["key_errors"] = sum(1 for k in report["key_audit"] if k["level"] == "error")
    report["key_warnings"] = sum(1 for k in report["key_audit"] if k["level"] == "warn")
    report["ok"] = all(s["ok"] for s in report["scenarios"]) and report["key_errors"] == 0
    report["marking_ok"] = all(s["ok"] for s in report["scenarios"])
    report["seconds"] = round(time.time() - t0, 2)
    report["ran_at"] = timezone.now().isoformat()
    return report


# ============================================================================================ manual test: an administrator sits the exam
def _plain(t):
    t = re.sub(r"<[^>]+>", " ", str(t))
    return re.sub(r"\s+", " ", t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")).strip()


def describe(p, resp):
    """An answer (the student's or the key) as readable text."""
    k, c = p["qtype"], p.get("content") or {}
    if resp is None or resp in ("", [], {}):
        return "(no answer)"
    opt = {o["id"]: _plain(o.get("text", "")) or "(picture)" for o in c.get("options") or []}
    if k == "mcq_single":
        return opt.get(resp, str(resp))
    if k == "mcq_multi":
        return ", ".join(opt.get(x, str(x)) for x in resp) if isinstance(resp, list) else str(resp)
    if k == "true_false":
        return "True" if resp is True else "False" if resp is False else str(resp)
    if k == "matching" and isinstance(resp, dict):
        left = {x["id"]: _plain(x.get("text", "")) for x in c.get("left") or []}
        right = {x["id"]: _plain(x.get("text", "")) for x in c.get("right") or []}
        return "; ".join(f"{left.get(l, l)} → {right.get(r, r)}" for l, r in resp.items())
    if k == "ordering" and isinstance(resp, list):
        item = {x["id"]: _plain(x.get("text", "")) for x in c.get("items") or []}
        return " → ".join(item.get(x, str(x)) for x in resp)
    if k == "fill_multi" and isinstance(resp, dict):
        words = {w["id"]: w["text"] for w in c.get("bank") or []}
        return "; ".join(f"{b}: {_plain(words.get(v, v))}" for b, v in resp.items())
    return _plain(resp)


def key_text(p):
    a, k = p["answer"], p["qtype"]
    if k in ("mcq_single", "mcq_multi", "true_false"):
        return describe(p, a["correct"])
    if k == "matching":
        return describe(p, a["pairs"])
    if k == "ordering":
        return describe(p, a["order"])
    if k == "fill_blank":
        parts = [str(x) for x in a.get("accepted", [])]
        if a.get("numeric"):
            parts.append(f"{a['numeric']['value']:g} (± {a['numeric']['tolerance']:g})")
        return " / ".join(parts)
    if k == "fill_multi":
        return "; ".join(f"{b}: {' / '.join(map(str, s.get('accepted', [])))}" for b, s in (a.get("blanks") or {}).items())
    return ""


def manual_paper(exam, seed=None):
    """The paper as a student would see it (no answers, no explanations), for an administrator to answer on screen. Nothing is saved."""
    seed = seed if seed is not None else random.SystemRandom().randrange(1, 2**31)
    qs = [q for q in exam.questions.order_by("position", "pk") if not q.voided]
    if exam.shuffle_questions:
        random.Random(seed).shuffle(qs)
    return {"seed": seed,
            "exam": {"id": exam.pk, "title": exam.title, "subject": exam.subject.name, "duration_minutes": exam.duration_minutes, "allow_skip": exam.allow_skip,
                     "questions": len(qs), "total_marks": round(sum(q.payload["marks"] for q in qs), 2), "rules_text": exam.rules_text},
            "questions": [public_question(q, seed, exam.shuffle_options) for q in qs]}


def run_manual(exam, answers, order=None):
    """Mark the administrator's own answers with the real start / answer / submit / marking code, inside a transaction that is rolled back.
    answers: {question id: response} (the ids on the paper above). Returns what a student would see at once, plus the check against the independent calculation."""
    source = list(exam.questions.order_by("position", "pk"))
    scale = SchoolSettings.load().grade_scale
    out = {}
    try:
        with transaction.atomic():
            now = timezone.now()
            seed = random.SystemRandom().randrange(1, 10**6)
            clone, cls, settings_ = _make_clone(exam, source, seed)
            Exam.objects.filter(pk=clone.pk).update(allow_skip=True)  # the sandbox lets a blank through (it marks 0, the same as unanswered)
            clone.allow_skip = True
            cl = list(clone.questions.order_by("position", "pk"))
            to_clone = {s.pk: k.pk for s, k in zip(source, cl)}
            to_source = {v: s for s, v in zip(source, to_clone.values())}
            student = User.objects.create(username=f"selftest-manual-{seed}", role=User.Role.STUDENT, school_class=cls, first_name="Manual", last_name="Test", is_active=True)
            student.set_unusable_password()
            student.save(update_fields=["password"])
            attempt = services.start_attempt(clone, student, now=now)
            given, errors = {}, []
            sent = {to_clone[int(k)]: v for k, v in (answers or {}).items() if str(k).isdigit() and int(k) in to_clone}
            for qid in list(attempt.order):
                resp = sent.get(qid)
                try:
                    if resp in (None, "", [], {}):
                        services.submit_answer(attempt.pk, student, qid, None, skip=True, now=now)
                    else:
                        services.submit_answer(attempt.pk, student, qid, resp, now=now)
                        given[qid] = resp
                except ExamError as e:
                    errors.append(f"A question could not be answered: {e.message}")
                    services.submit_answer(attempt.pk, student, qid, None, skip=True, now=now)
            services.finalize_attempt(attempt.pk, now)
            attempt = Attempt.objects.get(pk=attempt.pk)
            rows, mism, exp_score, exp_pct, result = _compare(clone, attempt, given, scale, exam.pass_mark_percent, settings_)
            by_clone = {r["pk"]: r for r in rows}
            shown = []
            for eq_clone_pk, src in to_source.items():
                r = by_clone.get(eq_clone_pk)
                if not r or src.voided:
                    continue
                p = src.payload
                shown.append({"id": src.pk, "type": p["qtype"], "prompt": _plain(p.get("prompt", ""))[:300], "marks": p["marks"], "topic": p.get("topic") or "",
                              "your_answer": describe(p, given.get(eq_clone_pk)), "key": key_text(p), "explanation": _plain(p.get("explanation", "")),
                              "awarded": r["awarded"], "expected": r["expected"], "ok": r["ok"], "answered": eq_clone_pk in given,
                              "state": "full" if r["awarded"] >= p["marks"] - 0.005 else "none" if r["awarded"] <= 0 else "part"})
            pos = {q: i for i, q in enumerate(order or [])}
            shown.sort(key=lambda s: pos.get(s["id"], 10**6))
            for i, s in enumerate(shown, 1):
                s["number"] = i
            out = {"result": {"score": result.score, "total": result.total, "percent": result.percent, "grade": result.grade, "points": result.points, "passed": result.passed,
                              "pass_mark": exam.pass_mark_percent, "answered": len(given), "questions": len(shown)},
                   "rows": shown, "agrees": not mism and not errors, "problems": mism + errors, "key_audit": audit_key(source),
                   "partial": exam.partial_marks, "negative": exam.negative_marking}
            raise _Rollback()
    except _Rollback:
        pass
    return out


# ============================================================================================ the page's API
@api_view(["GET"])
@permission_classes([IsAdminRole])
def options(request):
    exams = Exam.objects.select_related("subject").order_by("-created_at")[:300]
    return Response({"exams": [{"id": e.pk, "title": e.title, "subject": e.subject.name, "status": e.status, "questions": e.questions.filter(voided=False).count(),
                                "start_at": e.start_at} for e in exams],
                     "scenarios": [{"key": k, "label": l} for k, l in SCENARIOS]})


@api_view(["POST"])
@permission_classes([IsAdminRole])
def run(request, exam_id):
    try:
        exam = Exam.objects.select_related("subject").get(pk=exam_id)
    except Exam.DoesNotExist:
        return Response({"detail": "Exam not found."}, status=404)
    keys = request.data.get("scenarios") or None
    seed = request.data.get("seed")
    report = run_selftest(exam, keys, int(seed) if str(seed or "").isdigit() else None)
    audit(request.user, "exam.selftest", f"exam {exam.pk}", ok=report["ok"], marking_ok=report["marking_ok"], key_errors=report.get("key_errors", 0))
    return Response(report)


@api_view(["GET", "POST"])
@permission_classes([IsAdminRole])
def manual(request, exam_id):
    """GET: the paper to answer. POST {answers, order}: mark it. Neither saves anything."""
    try:
        exam = Exam.objects.select_related("subject").get(pk=exam_id)
    except Exam.DoesNotExist:
        return Response({"detail": "Exam not found."}, status=404)
    if request.method == "GET":
        paper = manual_paper(exam)
        if not paper["questions"]:
            return Response({"detail": "This exam has no questions yet."}, status=409)
        return Response(paper)
    answers = request.data.get("answers")
    order = request.data.get("order")
    if not isinstance(answers, dict):
        return Response({"detail": "Send your answers."}, status=400)
    report = run_manual(exam, answers, [int(x) for x in order if str(x).isdigit()] if isinstance(order, list) else None)
    audit(request.user, "exam.manual_test", f"exam {exam.pk}", agrees=report["agrees"], percent=report["result"]["percent"])
    return Response(report)
