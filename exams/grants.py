"""Retake and extra-time permissions with conditions: the logic behind the "Retake & extra time" screen (/staff/retakes/).

Everything an administrator can decide, in one place:

  WHO       exact students (student_ids), or whole classes (class_ids), or a result group (outcomes / below_percent), or everyone (everyone).
            The LATEST attempt decides a student's result group, the same rule the Not submitted screen uses.
  WHAT      kind = "retake" (a new sitting) or "extra_time" (more minutes; added at once to a sitting in progress, else kept for her next start).
  WHEN      available_from  - she cannot start before this moment
            expires_at      - she cannot start after this moment (a sitting already started is never cut short)
  HOW LONG  duration_minutes - the length of this sitting (default: the exam's own), extra_minutes - added on top of it
  HOW MANY  attempts_allowed - one permission can cover up to 5 sittings
  IF SHE ALREADY HAS ONE   on_existing = "skip" (keep hers) or "replace" (take hers back and give the new one)

A permission is stored as an ExamGrant row. `used=False` always means "can still be used": a used-up or taken-back permission has used=True
(a taken-back one also has revoked_at). Nothing is ever deleted, so the history stays complete and every action is in the audit log.

  preview()  what WOULD happen, writes nothing (the screen shows it before the administrator confirms)
  issue()    gives the permissions (one transaction; safe to press twice)
  listing()  who holds what, with status: active / scheduled / expired / used / revoked
  revoke()   takes back permissions that were not used yet
Administrators only (the views check it).
"""
import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import ValidationError

from accounts.models import User
from core.models import audit
from . import services
from .models import Attempt, Exam, ExamGrant, PaperSheet, Result

log = logging.getLogger(__name__)

MAX_BATCH = 500  # students per request (a whole school year group fits)
DUPLICATE_WINDOW = timedelta(minutes=2)  # the same extra time pressed twice in a row is one grant, not two
OUTCOME_LABEL = {"not_started": "Did not sit", "writing": "Still writing", "timed_out": "Time ran out", "submitted": "Submitted"}
WHO_OUTCOMES = set(OUTCOME_LABEL) | {"failed"}


# ---------------------------------------------------------------- reading what the screen sent

def _ids(value, field):
    if value in (None, ""):
        return []
    if not isinstance(value, list) or len(value) > 5000:
        raise ValidationError({field: "Send a list of numbers."})
    try:
        return sorted({int(i) for i in value})
    except (TypeError, ValueError):
        raise ValidationError({field: "Ids must be numbers."})


def _int(value, field, lo, hi, default=None):
    if value in (None, ""):
        return default
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise ValidationError({field: "Give a whole number."})
    if not lo <= n <= hi:
        raise ValidationError({field: f"Choose a number from {lo} to {hi}."})
    return n


def _when(value, field):
    if value in (None, ""):
        return None
    dt = parse_datetime(str(value))
    if dt is None:
        raise ValidationError({field: "That date and time is not valid."})
    return timezone.make_aware(dt) if timezone.is_naive(dt) else dt


def parse_terms(data, now, strict=True):
    """The conditions, checked. `strict=False` (the preview) does not insist on a reason or on the number of extra minutes."""
    kind = data.get("kind") or ExamGrant.RETAKE
    if kind not in (ExamGrant.RETAKE, ExamGrant.EXTRA_TIME):
        raise ValidationError({"kind": "Choose retake or extra_time."})
    reason = (data.get("reason") or "").strip()
    if strict and len(reason) < 3:
        raise ValidationError({"reason": "Please give a reason (it is kept in the audit log)."})
    on_existing = data.get("on_existing") or "skip"
    if on_existing not in ("skip", "replace"):
        raise ValidationError({"on_existing": "Choose skip or replace."})
    terms = {"kind": kind, "reason": reason[:300], "on_existing": on_existing, "notify": data.get("notify", True) is not False,
             "available_from": None, "expires_at": None, "duration_minutes": None, "extra_minutes": 0, "attempts_allowed": 1}
    if kind == ExamGrant.EXTRA_TIME:
        minutes = _int(data.get("extra_minutes"), "extra_minutes", 1, 240)
        if minutes is None and strict:
            raise ValidationError({"extra_minutes": "Give the extra minutes (1 to 240)."})
        terms["extra_minutes"] = minutes or 0
        return terms
    terms["available_from"] = _when(data.get("available_from"), "available_from")
    terms["expires_at"] = _when(data.get("expires_at"), "expires_at")
    if terms["expires_at"] and terms["expires_at"] <= now:
        raise ValidationError({"expires_at": "That time has already passed."})
    if terms["available_from"] and terms["expires_at"] and terms["expires_at"] <= terms["available_from"]:
        raise ValidationError({"expires_at": "It must end after it opens."})
    terms["duration_minutes"] = _int(data.get("duration_minutes"), "duration_minutes", 5, 480)
    terms["extra_minutes"] = _int(data.get("extra_minutes"), "extra_minutes", 0, 240, 0)
    terms["attempts_allowed"] = _int(data.get("attempts_allowed"), "attempts_allowed", 1, 5, 1)
    return terms


# ---------------------------------------------------------------- who

def _states(exam, students):
    """{student_id: (outcome, result or None)} from each student's LATEST attempt (a received paper sheet counts as submitted)."""
    ids = [s.pk for s in students]
    latest = {}
    for a in exam.attempts.filter(student_id__in=ids).order_by("attempt_no"):
        latest[a.student_id] = a
    results = {r.attempt_id: r for r in Result.objects.filter(attempt_id__in=[a.pk for a in latest.values()])}
    paper = set(PaperSheet.objects.filter(exam=exam, received_at__isnull=False, student_id__in=ids).values_list("student_id", flat=True))
    out = {}
    for s in students:
        a = latest.get(s.pk)
        if a is None:
            outcome = "submitted" if s.pk in paper else "not_started"
        elif a.status == Attempt.IN_PROGRESS:
            outcome = "writing"
        elif a.status == Attempt.AUTO_SUBMITTED:
            outcome = "timed_out"
        else:
            outcome = "submitted"
        out[s.pk] = (outcome, results.get(a.pk) if a else None)
    return out


def _name(u):
    return f"{u.first_name} {u.last_name}".strip() or u.username


def select(exam, who):
    """The students `who` describes: (students, states, not_eligible). Raises a friendly error when nothing was chosen or it is too many."""
    if not isinstance(who, dict):
        raise ValidationError({"who": "Say who should get it."})
    eligible = services.eligible_students(exam).select_related("school_class")
    student_ids = _ids(who.get("student_ids"), "student_ids")
    not_eligible = 0
    if student_ids:  # exact students: the other choices are ignored
        pool = list(eligible.filter(pk__in=student_ids))
        not_eligible = len(student_ids) - len(pool)
        states = _states(exam, pool)
    else:
        class_ids = _ids(who.get("class_ids"), "class_ids")
        outcomes = who.get("outcomes") or []
        if not isinstance(outcomes, list) or any(o not in WHO_OUTCOMES for o in outcomes):
            raise ValidationError({"outcomes": "Unknown result group."})
        below = who.get("below_percent")
        below = None if below in (None, "") else _int(below, "below_percent", 1, 100)
        everyone = who.get("everyone") is True
        if not (class_ids or outcomes or below is not None or everyone):
            raise ValidationError({"who": "Choose students, a class or a result group."})
        pool = list(eligible.filter(school_class_id__in=class_ids)) if class_ids else list(eligible)
        states = _states(exam, pool)
        if outcomes or below is not None:  # any of the chosen groups
            def wanted(s):
                outcome, res = states[s.pk]
                return (outcome in outcomes
                        or ("failed" in outcomes and res is not None and not res.passed)
                        or (below is not None and res is not None and res.percent < below))
            pool = [s for s in pool if wanted(s)]
    pool.sort(key=lambda s: ((s.school_class.form_level, str(s.school_class)) if s.school_class_id else (99, ""), _name(s).lower(), s.pk))
    if len(pool) > MAX_BATCH:
        raise ValidationError({"who": f"That is {len(pool)} students. Choose at most {MAX_BATCH} at a time (for example one class at a time)."})
    return pool, states, not_eligible


def _plan(exam, students, terms, by, now):
    """What would happen to each student: new | replace | skip."""
    ids = [s.pk for s in students]
    if terms["kind"] == ExamGrant.RETAKE:
        have = set(services.active_retakes(exam, now).filter(student_id__in=ids).values_list("student_id", flat=True))
        return {s.pk: (("replace" if terms["on_existing"] == "replace" else "skip") if s.pk in have else "new") for s in students}
    recent = ExamGrant.objects.filter(exam=exam, kind=ExamGrant.EXTRA_TIME, student_id__in=ids, granted_by=by, reason=terms["reason"],
                                      extra_minutes=terms["extra_minutes"], created_at__gte=now - DUPLICATE_WINDOW)
    twice = set(recent.values_list("student_id", flat=True))
    return {s.pk: ("skip" if s.pk in twice else "new") for s in students}


def _breakdown(students, states, plan):
    new = [s for s in students if plan[s.pk] != "skip"]
    return {"never_started": sum(1 for s in new if states[s.pk][0] == "not_started"),
            "still_writing": sum(1 for s in new if states[s.pk][0] == "writing"),
            "finished": sum(1 for s in new if states[s.pk][0] not in ("not_started", "writing"))}


def _check_exam(exam):
    if exam.status == Exam.DRAFT or not exam.start_at:
        raise ValidationError({"detail": "That exam has not been scheduled yet."})


# ---------------------------------------------------------------- preview

def preview(exam, who, data, by, now=None):
    """What would happen, nothing written. The screen shows this and asks the administrator to confirm."""
    now = now or timezone.now()
    _check_exam(exam)
    services.sync_exam(exam, now)
    terms = parse_terms(data, now, strict=False)
    students, states, not_eligible = select(exam, who)
    plan = _plan(exam, students, terms, by, now)
    bd = _breakdown(students, states, plan)
    sample = []
    for s in students[:40]:
        outcome, res = states[s.pk]
        sample.append({"id": s.pk, "name": _name(s), "class": str(s.school_class) if s.school_class_id else "-", "index": s.index_number,
                       "outcome": outcome, "outcome_label": OUTCOME_LABEL[outcome], "percent": round(res.percent, 1) if res else None, "action": plan[s.pk]})
    return {"matched": len(students), "not_eligible": not_eligible,
            "will_get": sum(1 for v in plan.values() if v == "new"), "will_replace": sum(1 for v in plan.values() if v == "replace"),
            "already_has": sum(1 for v in plan.values() if v == "skip"), "breakdown": bd, "sample": sample,
            "by_outcome": {k: sum(1 for s in students if states[s.pk][0] == k) for k in OUTCOME_LABEL}}


# ---------------------------------------------------------------- issue

def _body_key(terms, now):
    opens = terms["available_from"] if terms["available_from"] and terms["available_from"] > now else None
    if opens and terms["expires_at"]:
        return "retake.window.body"
    if opens:
        return "retake.later.body"
    return "retake.until.body" if terms["expires_at"] else "retake.body"


def _terms_for_audit(terms):
    return {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in terms.items() if k not in ("reason", "notify") and v not in (None, 0)}


def issue(exam, who, data, by, now=None):
    now = now or timezone.now()
    _check_exam(exam)
    terms = parse_terms(data, now)
    services.sync_exam(exam, now)
    kind = terms["kind"]
    with transaction.atomic():
        exam = Exam.objects.select_for_update().get(pk=exam.pk)  # two administrators pressing together are handled one after the other
        students, states, not_eligible = select(exam, who)
        if not students:
            raise ValidationError({"detail": "Nobody matches, so nothing was given."})
        plan = _plan(exam, students, terms, by, now)
        replace_ids = [s.pk for s in students if plan[s.pk] == "replace"]
        if replace_ids:  # her old permission is taken back, kept in the history
            services.active_retakes(exam, now).filter(student_id__in=replace_ids).update(used=True, revoked_at=now, revoked_by=by)
        receivers = [s for s in students if plan[s.pk] != "skip"]
        live = {}
        if kind == ExamGrant.EXTRA_TIME:  # a student writing right now gets the minutes at once (a power cut in the middle of the exam)
            live = {a.student_id: a for a in Attempt.objects.select_for_update().filter(exam=exam, status=Attempt.IN_PROGRESS, student__in=receivers)}
        rows = []
        for s in receivers:
            applied = kind == ExamGrant.EXTRA_TIME and s.pk in live
            if applied:
                live[s.pk].deadline_at += timedelta(minutes=terms["extra_minutes"])
                live[s.pk].save(update_fields=["deadline_at"])
            rows.append(ExamGrant(exam=exam, student=s, kind=kind, reason=terms["reason"], granted_by=by, extra_minutes=terms["extra_minutes"],
                                  available_from=terms["available_from"], expires_at=terms["expires_at"], duration_minutes=terms["duration_minutes"],
                                  attempts_allowed=terms["attempts_allowed"], used=applied, used_at=now if applied else None))
        ExamGrant.objects.bulk_create(rows)
        bd = _breakdown(students, states, plan)
        if receivers:
            audit(by, "exam.grant.retake.bulk" if kind == ExamGrant.RETAKE else "exam.grant.extra_time.bulk", exam.pk, count=len(receivers),
                  usernames=[s.username for s in receivers][:MAX_BATCH], reason=terms["reason"], replaced=len(replace_ids),
                  skipped=sum(1 for v in plan.values() if v == "skip"), conditions=_terms_for_audit(terms), **bd)
    notified = False
    if kind == ExamGrant.RETAKE and terms["notify"] and receivers:  # the permission is already saved: a failing notification must never undo it
        try:
            from notifications.services import notify_i18n
            notify_i18n([s.pk for s in receivers], "retake_allowed", "retake.title", _body_key(terms, now),
                        {"title": exam.title, "when_dt": terms["available_from"] if terms["available_from"] and terms["available_from"] > now else None,
                         "until_dt": terms["expires_at"]},
                        key=f"retake:{exam.pk}:{int(now.timestamp())}", data={"exam_id": exam.pk})
            notified = True
        except Exception:
            log.exception("retake notification failed for exam %s", exam.pk)
    return {"ok": True, "matched": len(students), "granted": len(receivers), "replaced": len(replace_ids),
            "already_allowed": sum(1 for v in plan.values() if v == "skip"), "not_eligible": not_eligible, "breakdown": bd, "notified": notified}


# ---------------------------------------------------------------- list and take back

def status_of(g, now):
    if g.revoked_at:
        return "revoked"
    if g.used:
        return "used"
    if g.expires_at and g.expires_at <= now:
        return "expired"
    if g.available_from and g.available_from > now:
        return "scheduled"
    return "active"


def listing(exam, params, now=None):
    """Every permission of this exam, newest first, with counts by status. params: status=a,b  kind=retake|extra_time  q=<name/index>  class=<id>  limit  offset."""
    now = now or timezone.now()
    grants = list(ExamGrant.objects.filter(exam=exam).select_related("student__school_class", "granted_by").order_by("-created_at", "-pk")[:5000])
    rows = []
    for g in grants:
        s = g.student
        rows.append({"id": g.pk, "student_id": s.pk, "name": _name(s), "index": s.index_number, "class": str(s.school_class) if s.school_class_id else "-",
                     "class_id": s.school_class_id, "kind": g.kind, "status": status_of(g, now), "reason": g.reason,
                     "extra_minutes": g.extra_minutes, "duration_minutes": g.duration_minutes, "attempts_allowed": g.attempts_allowed, "uses": g.uses,
                     "available_from": g.available_from, "expires_at": g.expires_at, "created_at": g.created_at, "used_at": g.used_at,
                     "revoked_at": g.revoked_at, "granted_by": _name(g.granted_by) if g.granted_by_id else ""})
    summary = {k: sum(1 for r in rows if r["status"] == k) for k in ("active", "scheduled", "expired", "used", "revoked")}
    summary["total"] = len(rows)
    wanted = [x for x in (params.get("status") or "").split(",") if x]
    kind = params.get("kind") or ""
    q = (params.get("q") or "").strip().lower()
    cls = params.get("class") or ""
    shown = [r for r in rows
             if (not wanted or r["status"] in wanted) and (not kind or r["kind"] == kind) and (not cls or str(r["class_id"]) == cls)
             and (not q or all(part in f"{r['name']} {r['index']}".lower() for part in q.split()))]
    limit = _int(params.get("limit"), "limit", 1, 500, 200)
    offset = _int(params.get("offset"), "offset", 0, 100000, 0)
    return {"summary": summary, "total": len(shown), "rows": shown[offset:offset + limit]}


def revoke(exam, by, grant_ids=None, student_ids=None, kind=None, action="exam.grant.revoke", now=None):
    """Take back permissions that were not used yet. A student who already started keeps her attempt. Returns how many were taken back."""
    now = now or timezone.now()
    with transaction.atomic():
        qs = ExamGrant.objects.select_for_update().filter(exam=exam, used=False)
        if grant_ids is not None:
            qs = qs.filter(pk__in=grant_ids)
        if student_ids is not None:
            qs = qs.filter(student_id__in=student_ids)
        if kind:
            qs = qs.filter(kind=kind)
        rows = list(qs)
        if rows:
            ExamGrant.objects.filter(pk__in=[g.pk for g in rows]).update(used=True, revoked_at=now, revoked_by=by)
            names = dict(User.objects.filter(pk__in={g.student_id for g in rows}).values_list("pk", "username"))
            audit(by, action, exam.pk, count=len(rows), usernames=[names.get(g.student_id, "") for g in rows][:MAX_BATCH],
                  kinds=sorted({g.kind for g in rows}))
    return len(rows)
