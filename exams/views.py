import json
import logging
import random
from datetime import timedelta

from django.core.cache import cache
from django.db import transaction
from django.db.models import Avg, Count, Max, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action, api_view, permission_classes, throttle_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from academics.models import TeacherAssignment
from accounts.models import User
from accounts.permissions import IsAdminRole, IsStaffUser, IsStudent
from core.models import SchoolSettings, audit
from core.pagination import paginate
from core.views import online_ids
from questions import shares
from questions.models import Question
from questions.views import QuestionSerializer
from proctoring import services as proctoring
from . import corrections, grants, myresults, services
from .sections import SECTION_ORDER, letters, qtype_rank
from . import timing
from .models import Answer, Attempt, AttemptEvent, BuilderDraft, Exam, ExamGrant, ExamQuestion, Result, SavedQuestion
from .services import ExamError

MAX_RETAKE_BATCH = 500  # students per retake request (a whole school year group fits)


def _err(e):
    return Response({"detail": e.message, "code": e.code}, status=e.status)


# =============================================================== student side
# Every query below is filtered by request.user. A student can never reach another
# student's attempt or result, whatever id she types (BR-07, RES-08).

def _exam_card(exam, student, now, retake=None):
    last = exam.attempts.filter(student=student).order_by("-attempt_no").first()
    if retake is None:
        retake = services.pending_retake(exam, student, now) is not None  # an administrator has allowed her to sit this exam (and it is open and not expired)
    if last and last.status == Attempt.IN_PROGRESS:
        state = "in_progress"
    elif last:
        state = "open" if retake else "done"
    elif now < exam.start_at:
        state = "upcoming"
    elif retake or now <= exam.start_at + timedelta(minutes=services.late_entry_minutes(exam)):
        state = "open"
    else:
        state = "missed"
    q_count, q_marks = exam.question_stats()  # one light query (marks only)
    return {
        "id": exam.pk, "title": exam.title, "subject": exam.subject.name, "start_at": exam.start_at,
        "end_at": exam.end_at, "duration_minutes": exam.duration_minutes,
        "question_count": q_count, "total_marks": q_marks,
        "rules_text": exam.rules_text or SchoolSettings.load().rules_text,  # the exam's own rules, else the school's default (Staff → Settings)
        "state": state, "retake": bool(retake) and state == "open",
        "attempt_id": last.pk if last else None, "server_time": now,
    }


@api_view(["GET"])
@permission_classes([IsStudent])
def student_exams(request):
    """HOME-01/02: upcoming (and today's) exams for the banner, ordered by date."""
    now = timezone.now()
    exams = list(services.exams_for_student(request.user).select_related("subject"))
    for e in exams:
        if e.status != Exam.PUBLISHED:
            services.sync_exam(e, now)
    allowed = services.retake_exam_ids(request.user, exams, now)  # an exam she may sit now through a retake permission stays on her list however old it is
    writing = set(Attempt.objects.filter(student=request.user, status=Attempt.IN_PROGRESS, exam__in=exams).values_list("exam_id", flat=True))
    exams = [e for e in exams if e.end_at and (e.end_at > now - timedelta(days=1) or e.pk in allowed or e.pk in writing)]  # a late sitting in progress must never vanish
    exams.sort(key=lambda e: e.start_at)
    return Response([_exam_card(e, request.user, now, retake=e.pk in allowed) for e in exams])


@api_view(["GET"])
@permission_classes([IsStudent])
def student_calendar(request):
    """The student's own exams (her class, or given to her by name) as a PDF timetable or an .ics file for her phone."""
    u = request.user
    who = _person(u) + (f" · {u.school_class}" if getattr(u, "school_class_id", None) else "")
    return _calendar_download(request, services.exams_for_student(u), who, with_classes=False)


# What the phone check on the pre-exam screen may report (anything else is stored as "other"/"unknown": it is only a hint for a teacher).
_GPS_WORDS = {"ok", "weak", "insecure", "unsupported", "in_app", "policy", "site_denied", "services_off", "no_signal", "unknown"}
_OS_WORDS = {"android", "ios", "other"}


class DeviceCheckThrottle(UserRateThrottle):
    """The rate is set here (like AttemptEventThrottle), so no settings change is needed."""
    scope = "device_check"
    rate = "30/min"


@api_view(["POST"])
@permission_classes([IsStudent])
@throttle_classes([DeviceCheckThrottle])
def student_device_check(request, exam_id):
    """The optional location check did not pass, or location is only rough: remember WHY, so a teacher who is helping
    the student can see it in the audit log (action device.check.failed). The same reason is kept once every 5 minutes, so
    pressing "Check again" ten times writes one line. Nothing is stored when location works. Wi-Fi and Bluetooth are not checked."""
    exam = get_object_or_404(services.exams_for_student(request.user), pk=exam_id)  # only an exam that is hers (her class, or given to her by name)
    data = request.data if hasattr(request.data, "get") else {}
    pick = lambda key, allowed, other: (str(data.get(key) or "")[:20] if str(data.get(key) or "")[:20] in allowed else other)
    gps, os_ = pick("gps", _GPS_WORDS, "unknown"), pick("os", _OS_WORDS, "other")
    if gps == "ok":
        return Response({"ok": True, "logged": False})
    fresh = cache.add(f"devchk:{request.user.pk}:{exam.pk}:{gps}", 1, 300)
    if fresh:
        audit(request.user, "device.check.failed", exam.pk, gps=gps, os=os_)
    return Response({"ok": True, "logged": bool(fresh)})


@api_view(["POST"])
@permission_classes([IsStudent])
def student_start(request, exam_id):
    exam = get_object_or_404(services.exams_for_student(request.user), pk=exam_id)
    if not request.data.get("agree_rules"):  # EDAY-02
        return Response({"detail": "Please tick that you have read and agree to the rules.", "code": "rules"}, status=400)
    fix = None
    if proctoring.enabled():
        # Terms + Privacy policy (which cover location monitoring) must be accepted for every exam. Location itself is
        # OPTIONAL: a valid position is stored when the phone sends one, but the exam starts with or without it.
        if not request.data.get("accept_legal"):
            return Response({"detail": "Please accept the Terms of use and the Privacy policy before you begin.", "code": "legal"}, status=400)
        fix = proctoring.parse_fix(request.data.get("location") or {})
    try:
        attempt = services.start_attempt(exam, request.user)
    except ExamError as e:
        return _err(e)
    dev = proctoring.spoof.clean_device(request.data.get("device"))
    if dev and attempt.status == Attempt.IN_PROGRESS and not attempt.device_id:
        Attempt.objects.filter(pk=attempt.pk, device_id="").update(device_id=dev, device_seen_at=timezone.now())
    if proctoring.enabled():
        proctoring.record_acceptance(request.user, exam)
        if fix:
            proctoring.ingest(attempt, fix, speed=None, heading=None, sensors=request.data.get("sensors"), evaluate_now=False, **proctoring.client_info(request))  # the neighbour check waits for the 6-second pings: hundreds of starts in one second must stay cheap
    return Response(services.attempt_state(attempt), status=201)


def _own_attempt(request, attempt_id):
    a = get_object_or_404(Attempt.objects.select_related("exam", "student"), pk=attempt_id, student=request.user)
    if a.status == Attempt.IN_PROGRESS:  # "the exam browser is still here": at most one tiny UPDATE per 30 s per student
        now = timezone.now()
        if not a.device_seen_at or (now - a.device_seen_at).total_seconds() > 30:
            Attempt.objects.filter(pk=a.pk).update(device_seen_at=now)
    return a


@api_view(["GET"])
@permission_classes([IsStudent])
def attempt_current(request, attempt_id):
    """Resume point after refresh / reconnect / phone restart (EDAY-06). Time comes from the server."""
    return Response(services.attempt_state(_own_attempt(request, attempt_id)))


@api_view(["POST"])
@permission_classes([IsStudent])
def attempt_answer(request, attempt_id):
    attempt = _own_attempt(request, attempt_id)
    try:
        services.submit_answer(
            attempt.pk, request.user, request.data.get("question_id"), request.data.get("response"),
            skip=bool(request.data.get("skip")), timeout=bool(request.data.get("timeout")), at=request.data.get("at"),
        )
    except ExamError as e:
        if e.code == "time_over":
            return Response({**services.attempt_state(attempt), "detail": e.message, "code": e.code}, status=409)
        if e.code == "locked":
            return Response({"detail": e.message, "code": e.code}, status=423)
        return _err(e)
    return Response(services.attempt_state(Attempt.objects.select_related("exam").get(pk=attempt.pk)))


@api_view(["POST"])
@permission_classes([IsStudent])
def attempt_finish(request, attempt_id):
    attempt = _own_attempt(request, attempt_id)
    services.finalize_attempt(attempt.pk)  # idempotent
    return Response(services.attempt_state(Attempt.objects.select_related("exam").get(pk=attempt.pk)))


class AttemptEventThrottle(UserRateThrottle):
    """SECURITY: the leave-screen endpoint writes a row per call. A real student leaves the screen a handful of times;
    this stops a script from filling the table. The rate is set here so no settings change is needed."""
    scope = "attempt_event"
    rate = "30/min"


@api_view(["POST"])
@permission_classes([IsStudent])
@throttle_classes([AttemptEventThrottle])
def attempt_event(request, attempt_id):
    attempt = _own_attempt(request, attempt_id)
    kind = request.data.get("kind")
    if attempt.status != Attempt.IN_PROGRESS or kind not in ("left_screen", "returned"):
        return Response({"ok": True})
    AttemptEvent.objects.create(attempt=attempt, kind=kind)
    if kind == "left_screen":
        locked_now, status = proctoring.note_leave(attempt.pk)  # one more exit; locks her when it goes over the limit
    else:
        locked_now, status = False, proctoring.leave_status(attempt)
    reason = proctoring.lock_reason(attempt.exam_id, request.user.pk)
    return Response({"ok": True, "locked": reason is not None, "lock_reason": reason or "", "locked_now": locked_now,
                     "left": status["used"], "limit": status["limit"], "auto_lock": status["enabled"]})


def _visible_result_or_404(request, attempt_id):
    attempt = _own_attempt(request, attempt_id)
    services.sync_exam(attempt.exam)
    if not services.result_visible(attempt):
        # Same answer as "does not exist": nothing leaks before publish time (BR-05, BR-06).
        return None, Response({"detail": "Your results are not ready yet.", "code": "not_ready",
                               "results_at": services.release_time(attempt)}, status=404)
    return attempt, None


def _result_payload(attempt, result):
    s = SchoolSettings.load()
    others = Result.objects.filter(exam=attempt.exam)
    out = {
        "attempt_id": attempt.pk, "exam": attempt.exam.title, "subject": attempt.exam.subject.name,
        "score": result.score, "total": result.total, "percent": result.percent, "grade": result.grade,
        "points": result.points, "passed": result.passed, "time_taken_seconds": result.time_taken_seconds,
        "full_exam": attempt.exam.allow_review,  # shows the "Full exam" tab
        "class_average_percent": round(others.aggregate(a=Avg("percent"))["a"] or 0, 1),  # anonymous (RES-03)
        "topics": [{"topic": t, "earned": v[0], "possible": v[1],
                    "percent": round(v[0] / v[1] * 100, 1) if v[1] else 0} for t, v in result.topic_stats.items()],
    }
    out["revise"] = [t["topic"] for t in sorted(out["topics"], key=lambda t: t["percent"]) if t["percent"] < 60][:3]  # RES-04
    if result.revision:  # re-marked after a correction: show what it was and why
        ch = result.changes.select_related("correction").order_by("-id").first()
        out["updated"] = {"at": result.corrected_at, "revision": result.revision, "previous": result.previous,
                          "reason": ch.correction.reason if ch else "", "question_number": ch.correction.number if ch else None}
    if s.show_class_position and attempt.student.school_class_id:
        mine = others.filter(student__school_class_id=attempt.student.school_class_id)
        out["class_position"] = mine.filter(score__gt=result.score).count() + 1
        out["class_size"] = mine.count()
    return out


@api_view(["GET"])
@permission_classes([IsStudent])
def my_results_pending(request):
    """Exams I have submitted whose results are not out yet, with the time they will be. Running sync_exam
    here publishes anything that is due (and sends the results-ready notification) without waiting for cron."""
    now = timezone.now()
    rows = []
    for a in Attempt.objects.filter(student=request.user).exclude(status=Attempt.IN_PROGRESS).select_related("exam__subject"):
        services.sync_exam(a.exam, now)
        if not services.result_visible(a, now):
            rows.append({"attempt_id": a.pk, "exam": a.exam.title, "subject": a.exam.subject.name,
                         "results_at": services.release_time(a), "server_time": now})
    return Response(sorted(rows, key=lambda r: r["results_at"]))


@api_view(["GET"])
@permission_classes([IsStudent])
def result_detail(request, attempt_id):
    attempt, err = _visible_result_or_404(request, attempt_id)
    if err:
        return err
    data = _result_payload(attempt, attempt.result)
    data.update(myresults.extras(attempt, attempt.result, _review_rows(attempt)))  # how the questions went, the previous exam, vs the class
    data["rewards"] = _rewards_for(attempt)  # RES-03: XP and badges earned from this exam
    return Response(data)


def _rewards_for(attempt):
    """Hand out any rewards that are due for this exam (once only) and report them. A problem in the
    gamification code must never stop a student seeing her result, so errors are logged and ignored."""
    try:
        from gamification import services as gamification

        gamification.reward_attempt(attempt)
        return gamification.rewards_for_attempt(attempt)
    except Exception:
        logging.getLogger(__name__).exception("rewards failed for attempt %s", attempt.pk)
        return None


@api_view(["GET"])
@permission_classes([IsStudent])
def result_review(request, attempt_id):
    """RES-05: read-only review, only after publish. Correct answers appear here and nowhere earlier."""
    attempt, err = _visible_result_or_404(request, attempt_id)
    if err:
        return err
    return Response(_review_rows(attempt))


@api_view(["GET"])
@permission_classes([IsStudent])
def result_full_exam(request, attempt_id):
    """The whole paper as she sat it: every question in paper order, grouped into sections, with her answer, the key and the explanation.
    Only after her result is visible, and only while an administrator has the full-exam review switched on for this exam."""
    attempt, err = _visible_result_or_404(request, attempt_id)
    if err:
        return err
    exam = attempt.exam
    if not exam.allow_review:
        return Response({"detail": "Your school has switched off the full exam review for this exam.", "code": "review_off"}, status=403)
    rows = _review_rows(attempt)
    sec = letters(r["type"] for r in rows)
    for r in rows:
        r["section"] = sec.get(r["type"], "")
    result = Result.objects.filter(attempt=attempt).first()
    titles = {k: (t, h) for k, t, h in SECTION_ORDER}
    return Response({
        "exam": {"title": exam.title, "subject": exam.subject.name, "duration_minutes": exam.duration_minutes,
                 "score": result.score if result else 0, "total": result.total if result else 0,
                 "percent": result.percent if result else 0, "grade": result.grade if result else ""},
        "sections": [{"letter": sec[k], "type": k, "title": titles[k][0], "instructions": titles[k][1]} for k, _, _ in SECTION_ORDER if k in sec],
        "questions": rows,
    })


def _review_rows(attempt):
    """Every question of a finished exam with her answer, the correct answer and the explanation. Only call it for an attempt whose
    results are visible to her (see _visible_result_or_404 / services.result_visible)."""
    answers = {a.exam_question_id: a for a in attempt.answers.all()}
    out = []
    for eq in attempt.exam.questions.all():
        a, p = answers.get(eq.pk), eq.payload
        out.append({
            "number": eq.position, "voided": eq.voided, "type": p["qtype"], "prompt": p["prompt"], "content": p["content"],
            "marks": p["marks"], "your_response": a.response if a else None, "skipped": bool(a and a.skipped), "timed_out": bool(a and a.timed_out),
            "marks_awarded": a.marks_awarded if a else 0, "correct_answer": p["answer"], "explanation": p.get("explanation", ""),
            "topic": p.get("topic", ""),
        })
    return out


def _study_card(attempt, row):
    """One question in the shape the revision screen needs (and the same shape the offline practice packs use)."""
    return {"key": f"{attempt.pk}:{row['number']}", "attempt_id": attempt.pk, "number": row["number"], "exam": attempt.exam.title,
            "subject": attempt.exam.subject.name, "type": row["type"], "prompt": row["prompt"], "content": row["content"],
            "marks": row["marks"], "answer": row["correct_answer"], "explanation": row["explanation"], "topic": row.get("topic", ""),
            "your_response": row["your_response"], "skipped": row["skipped"], "marks_awarded": row["marks_awarded"]}


MAX_SAVED = 300


@api_view(["GET", "POST"])
@permission_classes([IsStudent])
def saved_questions(request):
    """GET: the questions I bookmarked. POST {attempt_id, number}: bookmark one from my review (copied by the server, never by the phone)."""
    if request.method == "GET":
        rows = SavedQuestion.objects.filter(student=request.user).select_related("attempt__exam__subject")[:MAX_SAVED]
        return Response([{**r.snapshot, "id": r.pk, "saved_at": r.created_at} for r in rows])
    try:
        attempt_id, number = int(request.data.get("attempt_id")), int(request.data.get("number"))
    except (TypeError, ValueError):
        raise ValidationError({"detail": "Choose a question from your review."})
    attempt, err = _visible_result_or_404(request, attempt_id)
    if err:
        return err
    row = next((r for r in _review_rows(attempt) if r["number"] == number and not r["voided"]), None)
    if row is None:
        raise ValidationError({"detail": "That question could not be found."})
    if SavedQuestion.objects.filter(student=request.user).count() >= MAX_SAVED:
        raise ValidationError({"detail": f"You can keep up to {MAX_SAVED} saved questions. Remove some first."})
    obj, _ = SavedQuestion.objects.update_or_create(student=request.user, attempt=attempt, number=number,
                                                    defaults={"snapshot": _study_card(attempt, row)})
    return Response({"id": obj.pk, **obj.snapshot}, status=201)


@api_view(["DELETE"])
@permission_classes([IsStudent])
def saved_question_delete(request, pk):
    get_object_or_404(SavedQuestion, pk=pk, student=request.user).delete()
    return Response(status=204)


MISTAKE_EXAMS = 8      # the most recent exams with published results
MISTAKE_LIMIT = 150


@api_view(["GET"])
@permission_classes([IsStudent])
def my_mistakes(request):
    """Questions I got wrong or only partly right in exams whose results are published, newest exam first (for "retry my mistakes")."""
    now = timezone.now()
    cards = []
    attempts = (Attempt.objects.filter(student=request.user, result__isnull=False)
                .select_related("exam__subject").order_by("-exam__start_at", "-id")[:MISTAKE_EXAMS * 2])
    shown = 0
    for a in attempts:
        if shown >= MISTAKE_EXAMS or len(cards) >= MISTAKE_LIMIT:
            break
        if not services.result_visible(a, now):
            continue
        shown += 1
        for row in _review_rows(a):
            if row["voided"] or float(row["marks_awarded"] or 0) >= float(row["marks"]) - 1e-9:
                continue
            cards.append(_study_card(a, row))
    return Response(cards[:MISTAKE_LIMIT])


# =============================================================== staff side

def _person(u):
    return (f"{u.first_name} {u.last_name}".strip() or u.username) if u else ""


class ExamSerializer(serializers.ModelSerializer):
    question_count = serializers.SerializerMethodField()
    total_marks = serializers.ReadOnlyField()
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    class_names = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    submitted_by_name = serializers.SerializerMethodField()
    returned_by_name = serializers.SerializerMethodField()
    awaiting_scheduling = serializers.SerializerMethodField()

    class Meta:
        model = Exam
        fields = ["id", "title", "subject", "term", "classes", "students", "start_at", "end_at", "duration_minutes",
                  "pass_mark_percent", "rules_text", "shuffle_questions", "shuffle_options", "allow_skip",
                  "late_entry_minutes", "time_warnings", "partial_marks", "negative_marking", "negative_fraction", "allow_review",
                  "status", "question_count", "total_marks", "subject_name", "class_names", "created_at", "created_by",
                  "created_by_name", "submitted_at", "submitted_by", "submitted_by_name", "awaiting_scheduling",
                  "returned_at", "returned_by_name", "return_reason"]
        read_only_fields = ["status", "created_at", "created_by", "submitted_at", "submitted_by", "allow_review",
                            "returned_at", "return_reason"]  # allow_review has its own admin switch (review-switch)

    def get_question_count(self, o):
        return o.questions.filter(voided=False).count()

    def get_class_names(self, o):
        return [str(c) for c in o.classes.all()]

    def get_created_by_name(self, o):
        return _person(o.created_by)

    def get_submitted_by_name(self, o):
        return _person(o.submitted_by)

    def get_returned_by_name(self, o):
        return _person(o.returned_by) if o.returned_at else ""

    def get_awaiting_scheduling(self, o):
        """A teacher's draft that an administrator has not scheduled yet."""
        return o.status == Exam.DRAFT and o.submitted_at is not None

    def validate(self, d):
        s, e = d.get("start_at", getattr(self.instance, "start_at", None)), d.get("end_at", getattr(self.instance, "end_at", None))
        dur = d.get("duration_minutes", getattr(self.instance, "duration_minutes", 60))
        if s and e:
            if e <= s:
                raise serializers.ValidationError({"end_at": "The end time must be after the start time."})
            if dur > (e - s).total_seconds() / 60:
                raise serializers.ValidationError({"duration_minutes": "The duration is longer than the exam window."})
        return d


ADMIN_ONLY_FIELDS = {"term", "start_at", "end_at", "classes", "students", "pass_mark_percent", "rules_text",
                     "late_entry_minutes", "time_warnings"}  # EXM-02: admins schedule


def _teaches(user, subject_id):
    return user.is_admin_role or TeacherAssignment.objects.filter(teacher=user, subject_id=subject_id).exists()


# ---------------------------------------------------------------- exam calendar (PDF timetable / .ics)
def _calendar_download(request, exams, audience, with_classes):
    """The exams as a designed PDF calendar (?file=pdf, default) or an .ics file for the phone's calendar app (?file=ics).
    Drafts and exams without a date are never listed. Past exams are left out unless ?all=1."""
    from django.utils.text import slugify
    from analytics.views import _download, _logo_bytes
    from . import calendar_export as cx
    kind = request.query_params.get("file", "pdf")
    if kind not in ("pdf", "ics"):
        raise ValidationError({"detail": "Choose PDF or calendar file (.ics)."})
    now = timezone.localtime()
    exams = exams.exclude(status=Exam.DRAFT).filter(start_at__isnull=False).select_related("subject").prefetch_related("classes")
    if request.query_params.get("all") != "1":
        exams = exams.filter(Q(end_at__gte=now.replace(hour=0, minute=0, second=0, microsecond=0)) | Q(end_at__isnull=True, start_at__gte=now))
    events = []
    for e in exams.order_by("start_at")[:400]:
        n, marks = e.question_stats()
        start = timezone.localtime(e.start_at)
        events.append({"id": e.pk, "title": e.title, "subject": e.subject.name, "start": start, "end": start + timedelta(minutes=e.duration_minutes),
                       "duration": e.duration_minutes, "questions": n, "marks": marks, "status": e.status,
                       "classes": [str(c) for c in e.classes.all()] if with_classes else []})
    school = SchoolSettings.load()
    meta = {"school": school.school_name, "address": school.address, "contact": " | ".join(x for x in (school.contact_email, school.contact_phone) if x),
            "logo": _logo_bytes(school), "audience": audience, "tz_label": f"Times in {timezone.get_current_timezone()}", "tz_name": str(timezone.get_current_timezone()),
            "generated": now.strftime("%d %b %Y, %H:%M"), "host": request.get_host().split(":")[0]}
    name = f"{slugify(school.school_name) or 'school'}_exam-calendar_{now:%Y-%m-%d}"
    if kind == "ics":
        return _download(cx.ics(meta, events), "text/calendar; charset=utf-8", f"{name}.ics")
    return _download(cx.pdf(meta, events, now.date()), "application/pdf", f"{name}.pdf")


RETURN_REASON_MAX = 1000


@api_view(["GET"])
@permission_classes([IsStaffUser])
def returned_exams_active(request):
    """The papers an administrator sent back to this teacher that she has not closed the pop-up for (newest first)."""
    rows = (Exam.objects.filter(returned_to=request.user, returned_at__isnull=False, return_seen_at__isnull=True, submitted_at__isnull=True,
                                status=Exam.DRAFT).select_related("returned_by").order_by("-returned_at")[:5])
    return Response({"items": [{"id": e.pk, "title": e.title, "reason": e.return_reason, "returned_at": e.returned_at,
                                "returned_by": _person(e.returned_by)} for e in rows]})


@api_view(["POST"])
@permission_classes([IsStaffUser])
def returned_exam_dismiss(request, exam_id):
    """The teacher closed the pop-up. The reason stays on the exam until she submits it again."""
    Exam.objects.filter(pk=exam_id, returned_to=request.user, return_seen_at__isnull=True).update(return_seen_at=timezone.now())
    return Response({"ok": True})


class ExamViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffUser]
    serializer_class = ExamSerializer

    def get_queryset(self):
        qs = Exam.objects.select_related("subject", "created_by", "submitted_by").prefetch_related("classes")
        u = self.request.user
        if not u.is_admin_role:
            qs = qs.filter(subject__in=TeacherAssignment.objects.filter(teacher=u).values("subject"))
        return qs

    def _editable(self, exam):
        services.sync_exam(exam)
        if exam.status in (Exam.LIVE, Exam.CLOSED, Exam.PUBLISHED):
            raise PermissionDenied("A live or finished exam cannot be edited.")  # EXM-07
        if exam.status != Exam.DRAFT and not self.request.user.is_admin_role:
            raise PermissionDenied("Only an administrator can change a scheduled exam.")

    def perform_create(self, serializer):
        u = self.request.user
        subject = serializer.validated_data["subject"]
        if not _teaches(u, subject.pk):
            raise PermissionDenied("You can only create exams for your assigned subjects.")
        data = dict(serializer.validated_data)
        if not u.is_admin_role:
            for f in ADMIN_ONLY_FIELDS:
                data.pop(f, None)
        classes, students = data.pop("classes", None), data.pop("students", None)
        exam = Exam.objects.create(created_by=u, **data)
        if classes is not None:
            exam.classes.set(classes)
        if students is not None:
            exam.students.set(students)
        serializer.instance = exam

    def perform_update(self, serializer):
        exam = serializer.instance
        self._editable(exam)
        if not _teaches(self.request.user, exam.subject_id):
            raise PermissionDenied()
        if not self.request.user.is_admin_role:
            for f in ADMIN_ONLY_FIELDS:
                serializer.validated_data.pop(f, None)
        serializer.save()
        audit(self.request.user, "exam.edit", exam.pk)

    def perform_destroy(self, exam):
        if exam.status != Exam.DRAFT:
            raise PermissionDenied("Only a draft exam can be deleted.")
        audit(self.request.user, "exam.delete", exam.pk)
        exam.delete()

    @action(detail=True, methods=["get"], url_path="questions")
    def paper_questions(self, request, pk=None):
        """The exam's own copy of its questions (QB-11), for staff: needed to void a faulty question (EXM-08).
        Correct answers are not included here; only students never see them before results, and staff wrote them."""
        exam = self.get_object()
        rows = list(exam.questions.order_by("position"))
        sec = letters(r.payload.get("qtype") for r in rows)
        return Response([
            {"id": q.pk, "source": q.source_id, "position": q.position, "voided": q.voided, "void_reason": q.void_reason,
             "prompt": q.payload.get("prompt", ""), "qtype": q.payload.get("qtype"), "marks": q.payload.get("marks"),
             "topic": q.payload.get("topic", ""), "difficulty": q.payload.get("difficulty", ""),
             "time_limit_seconds": timing.limit_for(q.payload),
             "section": sec.get(q.payload.get("qtype"), "")}
            for q in rows])

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """A teacher hands the saved paper to the administrators. Records who and when (shown in the admin console).
        Submitting again after changes simply updates the time."""
        exam = self.get_object()
        services.sync_exam(exam)
        exam.refresh_from_db()
        if not _teaches(request.user, exam.subject_id):
            raise PermissionDenied()
        if exam.status != Exam.DRAFT:
            raise ValidationError({"detail": "Only a draft can be submitted. This exam is already " + exam.status + "."})
        if not exam.questions.filter(voided=False).exists():
            raise ValidationError({"detail": "Save the paper with at least one question before submitting."})
        exam.submitted_at, exam.submitted_by = timezone.now(), request.user
        exam.returned_at = exam.returned_by = exam.returned_to = exam.return_seen_at = None  # handed in again: the old return is answered
        exam.return_reason = ""
        exam.save(update_fields=["submitted_at", "submitted_by", "returned_at", "returned_by", "returned_to", "return_reason", "return_seen_at"])
        audit(request.user, "exam.submit", exam.pk, title=exam.title)
        return Response({"submitted_at": exam.submitted_at, "submitted_by_name": _person(request.user)})

    @action(detail=True, methods=["post"], url_path="send-back")
    def send_back(self, request, pk=None):
        """An administrator returns a submitted paper to the teacher who handed it in, with a reason (needed). The exam becomes an
        ordinary draft again that the teacher can edit and submit once more; she gets a pop-up with the reason and a bell notification."""
        if not request.user.is_admin_role:
            raise PermissionDenied()
        reason = str(request.data.get("reason") or "").strip()
        if len(reason) < 5:
            raise ValidationError({"reason": "Tell the teacher what to correct (at least a few words)."})
        if len(reason) > RETURN_REASON_MAX:
            raise ValidationError({"reason": f"Please keep the reason under {RETURN_REASON_MAX} characters."})
        with transaction.atomic():
            exam = Exam.objects.select_for_update().get(pk=self.get_object().pk)
            services.sync_exam(exam)
            exam.refresh_from_db()
            if exam.status != Exam.DRAFT or exam.submitted_at is None:
                raise ValidationError({"detail": "Only a paper that a teacher has submitted and that is not scheduled yet can be sent back."})
            teacher = exam.submitted_by or exam.created_by
            if teacher is None:
                raise ValidationError({"detail": "This paper has no teacher to send it back to."})
            now = timezone.now()
            exam.returned_at, exam.returned_by, exam.returned_to = now, request.user, teacher
            exam.return_reason, exam.return_seen_at = reason, None
            exam.submitted_at, exam.submitted_by = None, None
            exam.save(update_fields=["returned_at", "returned_by", "returned_to", "return_reason", "return_seen_at", "submitted_at", "submitted_by"])
        audit(request.user, "exam.send_back", exam.pk, title=exam.title, teacher=teacher.pk, reason=reason[:300])
        try:
            from notifications.services import notify
            notify([teacher], "exam_returned", f"Exam sent back: {exam.title}"[:160], reason[:300],
                   key=f"exam_returned:{exam.pk}:{int(now.timestamp())}", data={"exam_id": exam.pk})
        except Exception:
            logging.getLogger(__name__).exception("could not notify the teacher about a returned exam")
        return Response({"ok": True, "returned_to": _person(teacher)})

    @action(detail=True, methods=["post"])
    def duplicate(self, request, pk=None):
        """A fresh DRAFT copy of an exam: same subject, settings and questions, but no dates, no results and not submitted.
        A teacher gets the teacher-editable parts only (the administrator adds term, classes and dates, as for any new exam);
        an administrator's copy keeps the term, classes and named students too. The copy is named "Copy of ..." unless a title is sent."""
        src = self.get_object()
        if not _teaches(request.user, src.subject_id):
            raise PermissionDenied()
        admin = request.user.is_admin_role
        title = str(request.data.get("title") or "").strip()[:200]
        if not title:
            base = f"Copy of {src.title}"[:190]
            title, k = base, 1
            while Exam.objects.filter(title=title).exists():
                k += 1
                title = f"{base} ({k})"
        keep = {f: getattr(src, f) for f in ("duration_minutes", "shuffle_questions", "shuffle_options", "allow_skip", "partial_marks",
                                             "negative_marking", "negative_fraction", "allow_review")}
        if admin:
            keep.update({f: getattr(src, f) for f in ("pass_mark_percent", "rules_text", "late_entry_minutes", "time_warnings", "term")})
        with transaction.atomic():
            new = Exam.objects.create(title=title, subject=src.subject, status=Exam.DRAFT, created_by=request.user, **keep)
            if admin:
                new.classes.set(src.classes.all())
                new.students.set(src.students.all())
            rows = list(src.questions.filter(voided=False).order_by("position"))
            ExamQuestion.objects.bulk_create([ExamQuestion(exam=new, position=i, source_id=q.source_id, payload=json.loads(json.dumps(q.payload)))
                                              for i, q in enumerate(rows, start=1)])
        audit(request.user, "exam.duplicate", new.pk, source=src.pk, title=new.title, questions=len(rows))
        return Response(self.get_serializer(new).data, status=201)

    @action(detail=False, methods=["get"], url_path="calendar")
    def exam_calendar(self, request):
        """Staff: the scheduled exams as a PDF/.ics calendar. A teacher gets the exams of the subjects she teaches (get_queryset);
        ?ids=1,2,3 limits it to the exams currently shown in the list."""
        qs = self.get_queryset()
        ids = [int(x) for x in str(request.query_params.get("ids", "")).split(",") if x.strip().isdigit()][:400]
        if ids:
            qs = qs.filter(pk__in=ids)
        u = request.user
        who = _person(u)
        audience = (f"{who} · Administrator · all exams" if u.is_admin_role else f"{who} · Teacher") + (" · selected exams" if ids else "")
        return _calendar_download(request, qs, audience, with_classes=True)

    # ---- the question picker: approved questions of this exam's subject, paged and filtered ----
    @action(detail=True, methods=["get"])
    def bank(self, request, pk=None):
        exam = self.get_object()
        p = request.query_params
        me, admin = request.user, request.user.is_admin_role
        scope = p.get("scope")
        if admin:
            # An administrator may use any approved question of the subject (plus her own unapproved ones, labelled "Draft").
            base = Question.objects.filter(subject=exam.subject).filter(Q(status=Question.APPROVED) | Q(created_by=me, status__in=[Question.DRAFT, Question.SUBMITTED]))
            mine_count = base.filter(created_by=me).count()
            counts = {"mine": mine_count, "shared": 0, "others": base.count() - mine_count}
            base_scoped = base.filter(created_by=me) if scope == "mine" else base.exclude(created_by=me) if scope == "others" else base
        else:
            # A teacher uses her OWN questions (drafts shown, cannot be added until approved) and those other teachers SHARED with her.
            # Everyone else's approved questions are listed only so she can ask for them ("others": answers hidden, request button).
            allq = Question.objects.filter(subject=exam.subject)
            shared = shares.shared_ids(me)
            shelves = {"mine": allq.filter(created_by=me),
                       "shared": allq.filter(pk__in=shared, status=Question.APPROVED),
                       "others": allq.filter(status=Question.APPROVED, created_by__isnull=False).exclude(created_by=me).exclude(pk__in=shared)}
            counts = {k: v.count() for k, v in shelves.items()}
            scope = scope if scope in shelves else "mine"
            base = shelves["mine"] | shelves["shared"]
            base_scoped = shelves[scope]
        topics = sorted(set(base_scoped.exclude(topic="").values_list("topic", flat=True)))
        qs = base_scoped.annotate(used_count=Count("examquestion", filter=~Q(examquestion__exam=exam), distinct=True),
                           last_used=Max("examquestion__exam__start_at", filter=~Q(examquestion__exam=exam)))
        for f in ("topic", "difficulty", "qtype", "form_level"):
            if p.get(f):
                qs = qs.filter(**{f: p[f]})
        if p.get("q"):
            qs = qs.filter(Q(prompt__icontains=p["q"]) | Q(topic__icontains=p["q"]) | Q(subtopic__icontains=p["q"]))
        if p.get("usage") == "used":
            qs = qs.filter(used_count__gt=0)
        elif p.get("usage") == "unused":
            qs = qs.filter(used_count=0)
        qs = qs.order_by({"oldest": "created_at", "topic": "topic"}.get(p.get("sort"), "-created_at"), "-id")
        try:
            size = min(max(int(p.get("page_size", 10)), 1), 50)
            page = max(int(p.get("page", 1)), 1)
        except ValueError:
            raise ValidationError({"detail": "page and page_size must be numbers."})
        count = qs.count()
        pages = max(1, -(-count // size))
        page = min(page, pages)
        rows = list(qs[(page - 1) * size: page * size])
        data = QuestionSerializer(rows, many=True, context={"request": request}).data  # adds is_mine / created_by_name
        status = shares.status_map(me, [q.pk for q in rows]) if scope == "others" else {}
        data = [dict(shares.hidden(row), share=status.get(row["id"])) for row in data] if scope == "others" and not admin else data
        for row, q in zip(data, rows):
            row["used_count"], row["last_used"] = q.used_count, q.last_used
        return Response({"count": count, "page": page, "pages": pages, "page_size": size, "scope": scope or "",
                         "topics": topics, "total_approved": base.filter(status=Question.APPROVED).count(), "counts": counts, "results": data})

    # ---- the teacher's work in progress, kept on the server so she can log out and carry on later ----
    MAX_DRAFT_BYTES = 2_000_000

    @action(detail=True, methods=["get", "put", "delete"])
    def draft(self, request, pk=None):
        """Her own unsaved work for this exam (typed-but-unsaved questions, selection order, tab). One per teacher per exam.
        GET -> {"data": {...} | null, "updated_at": ...}; PUT {"data": {...}} saves it; DELETE throws it away."""
        exam = self.get_object()
        if not _teaches(request.user, exam.subject_id):
            raise PermissionDenied()
        row = BuilderDraft.objects.filter(exam=exam, user=request.user).first()
        if request.method == "GET":
            return Response({"data": row.data if row else None, "updated_at": row.updated_at if row else None})
        if request.method == "DELETE":
            if row:
                row.delete()
            return Response(status=204)
        data = request.data.get("data")
        if not isinstance(data, dict):
            raise ValidationError({"detail": "Nothing to save."})
        if len(json.dumps(data)) > self.MAX_DRAFT_BYTES:
            raise ValidationError({"detail": "This draft is too large to store. Save some of the questions first."})
        row, _ = BuilderDraft.objects.update_or_create(exam=exam, user=request.user, defaults={"data": data})
        return Response({"updated_at": row.updated_at})

    @action(detail=True, methods=["post"])
    def pick(self, request, pk=None):
        """Random questions by rule (topic / difficulty / how many) for the builder to add to its selection."""
        exam = self.get_object()
        self._editable(exam)
        exclude = {int(x) for x in request.data.get("exclude", []) if str(x).isdigit()}
        rng, out = random.SystemRandom(), []
        for rule in request.data.get("rules", []):
            pool = shares.usable(request.user, Question.objects.filter(subject=exam.subject, status=Question.APPROVED)).exclude(pk__in=exclude)
            for f in ("topic", "difficulty", "form_level"):
                if rule.get(f):
                    pool = pool.filter(**{f: rule[f]})
            pool, n = list(pool), int(rule.get("count", 0))
            if len(pool) < n:
                raise ValidationError({"rules": f"Only {len(pool)} unselected approved question(s) match {rule}; {n} requested."})
            for q in rng.sample(pool, n):
                exclude.add(q.pk)
                out.append(q)
        return Response(QuestionSerializer(out, many=True).data)

    # ---- paper: pick questions and/or random rules (EXM-01) --------------------------------
    @action(detail=True, methods=["post"])
    def paper(self, request, pk=None):
        exam = self.get_object()
        self._editable(exam)
        if not _teaches(request.user, exam.subject_id):
            raise PermissionDenied()
        ids = [int(x) for x in request.data.get("question_ids", []) if str(x).isdigit()]
        found = {q.pk: q for q in Question.objects.filter(pk__in=ids, subject=exam.subject)}
        chosen = {i: found[i] for i in ids if i in found}  # keeps the order the teacher picked
        not_allowed = shares.blocked(request.user, list(chosen), exam)  # a teacher uses her own questions, or ones a colleague approved for her
        if not_allowed:
            raise ValidationError({"question_ids": "You can only use your own questions, or questions another teacher has approved for you. "
                                                   f"Ask the owner first. Not allowed: {not_allowed}"})
        rng = random.SystemRandom()
        for rule in request.data.get("rules", []):
            pool = shares.usable(request.user, Question.objects.filter(subject=exam.subject, status=Question.APPROVED)).exclude(pk__in=chosen)
            for f in ("topic", "difficulty", "form_level"):
                if rule.get(f):
                    pool = pool.filter(**{f: rule[f]})
            pool, n = list(pool), int(rule.get("count", 0))
            if len(pool) < n:
                raise ValidationError({"rules": f"Only {len(pool)} approved question(s) match {rule}; {n} requested."})
            for q in rng.sample(pool, n):
                chosen[q.pk] = q
        not_ok = [q.pk for q in chosen.values() if q.status != Question.APPROVED]
        if not_ok:
            raise ValidationError({"question_ids": f"Only approved questions can be used. Not approved: {not_ok}"})
        if not chosen:
            raise ValidationError({"detail": "Choose at least one question."})
        overrides = request.data.get("time_limits") or {}  # {question id: seconds}: this exam's own limit for a question
        if not isinstance(overrides, dict):
            raise ValidationError({"time_limits": "Send the time limits as {question id: seconds}."})
        limits = {}
        for qid, secs in overrides.items():
            try:
                n = 0 if secs in (0, "0", None, "") else timing.clean_limit(secs)  # 0 = this exam has no limit on that question
            except ValueError as e:
                raise ValidationError({"time_limits": str(e)})
            if str(qid).isdigit():
                limits[int(qid)] = n
        exam.questions.all().delete()
        # Section A, B, C ... : grouped by type, in the order they were picked inside each section.
        ordered = sorted(chosen.values(), key=lambda q: qtype_rank(q.qtype))  # sorted() is stable
        for pos, q in enumerate(ordered, start=1):  # a private copy for this exam (QB-11)
            ExamQuestion.objects.create(exam=exam, position=pos, source=q, payload={
                "qtype": q.qtype, "prompt": q.prompt, "content": q.content, "answer": q.answer, "marks": q.marks,
                "explanation": q.explanation, "topic": q.topic, "subtopic": q.subtopic, "difficulty": q.difficulty,
                "language": q.language, "source_version": q.version,
                                # OFF unless the teacher switched it on: this exam's own choice, else the question's own (None = no time limit)
                "time_limit_seconds": (limits[q.pk] if q.pk in limits else q.time_limit_seconds) or None,
            })
        return Response({"questions": len(chosen), "total_marks": exam.total_marks})

    # ---- admin actions ----------------------------------------------------------------------
    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole])
    def schedule(self, request, pk=None):
        exam = self.get_object()
        self._editable(exam)
        problems = []
        if not (exam.start_at and exam.end_at):
            problems.append("Set the date, start time and end time.")
        if not exam.questions.exists():
            problems.append("Add questions to the paper.")
        if not exam.classes.exists() and not exam.students.exists():
            problems.append("Choose which classes or students sit this exam.")
        if exam.end_at and exam.end_at <= timezone.now():
            problems.append("The end time is in the past.")
        if problems:
            raise ValidationError({"detail": problems})
        exam.status = Exam.SCHEDULED
        exam.save(update_fields=["status"])
        audit(request.user, "exam.schedule", exam.pk)
        return Response({"status": exam.status})

    @action(detail=True, methods=["post"], url_path="review-switch", permission_classes=[IsAdminRole])
    def review_switch(self, request, pk=None):
        """Turn the students' full-exam review on or off for this exam. Works at any time, also after the results are out."""
        exam = self.get_object()
        allow = request.data.get("allow")
        if not isinstance(allow, bool):
            raise ValidationError({"detail": "Say whether students may review the full exam (true or false)."})
        if exam.allow_review != allow:
            exam.allow_review = allow
            exam.save(update_fields=["allow_review"])
            audit(request.user, "exam.review_on" if allow else "exam.review_off", exam.pk)
        return Response({"allow_review": exam.allow_review})

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole])
    def unschedule(self, request, pk=None):
        """Take a scheduled exam back to Draft (only before it starts)."""
        exam = self.get_object()
        services.sync_exam(exam)
        exam.refresh_from_db()
        if exam.status != Exam.SCHEDULED:
            raise ValidationError({"detail": "Only an exam that has not started yet can be unscheduled."})
        exam.status = Exam.DRAFT
        exam.save(update_fields=["status"])
        audit(request.user, "exam.unschedule", exam.pk)
        return Response({"status": exam.status})

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole])
    def close(self, request, pk=None):
        """Emergency close of a live exam. Everyone still writing is submitted and marked now;
        results still publish at the normal time (end + delay). Needs confirm=true and a reason."""
        exam = self.get_object()
        services.sync_exam(exam)
        exam.refresh_from_db()
        reason = (request.data.get("reason") or "").strip()
        if exam.status != Exam.LIVE:
            raise ValidationError({"detail": "Only a live exam can be closed early."})
        if request.data.get("confirm") is not True or not reason:
            raise ValidationError({"detail": "Send confirm=true and a reason to close the exam now."})
        now = timezone.now()
        exam.end_at = now
        exam.save(update_fields=["end_at"])
        for a in exam.attempts.filter(status=Attempt.IN_PROGRESS):
            services.finalize_attempt(a.pk, now, auto=True)
        services.sync_exam(exam, now)
        audit(request.user, "exam.close", exam.pk, reason=reason)
        return Response({"status": Exam.objects.get(pk=exam.pk).status})

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole], url_path="void-question")
    def void_question(self, request, pk=None):
        """EXM-08: void a faulty question after the exam; every affected result is recalculated."""
        exam = self.get_object()
        services.sync_exam(exam)
        if exam.status not in (Exam.CLOSED, Exam.PUBLISHED):
            raise ValidationError({"detail": "A question can be voided only after the exam has closed."})
        eq = get_object_or_404(exam.questions, pk=request.data.get("exam_question_id"))
        reason = (request.data.get("reason") or "").strip()
        if not reason:
            raise ValidationError({"reason": "Please give a reason."})
        eq.voided, eq.void_reason = True, reason[:300]
        eq.save(update_fields=["voided", "void_reason"])
        services.recompute_exam_results(exam)
        audit(request.user, "question.void", eq.pk, exam=exam.pk, reason=reason)
        return Response({"ok": True, "total_marks": exam.total_marks})

    # ---- a wrong answer key found after the exam: fix it and re-mark everything (exams/corrections.py) ----
    @action(detail=True, methods=["get"], url_path="question-key", permission_classes=[IsAdminRole])
    def question_key(self, request, pk=None):
        """The question with its CURRENT answer key and how the class answered it, for the correction screen (administrators only)."""
        exam = self.get_object()
        return Response(corrections.key_info(get_object_or_404(exam.questions, pk=request.query_params.get("eq"))))

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole], url_path="correct-question")
    def correct_question(self, request, pk=None):
        """Fix a question's answer key (and optionally its marks or explanation) after the exam closed. Every result of the exam is re-marked
        in one transaction and the students whose result moved are told. `preview: true` shows the effect and changes nothing.
        Body: exam_question_id, answer, [content], [marks], [explanation], reason, [preview], [notify], [update_bank]."""
        exam = self.get_object()
        d = request.data
        sent = d.get("fixes") or [d]  # several questions at once, or one
        try:
            fixes = [(int(x.get("exam_question_id")), {k: x[k] for k in ("answer", "content", "marks", "explanation") if k in x}) for x in sent]
        except (TypeError, ValueError, AttributeError):
            raise ValidationError({"detail": "Choose the question to correct."})
        try:
            return Response(corrections.correct_many(exam.pk, fixes, d.get("reason"), request.user, preview=d.get("preview") is True,
                                                     notify=d.get("notify") is not False, update_bank=d.get("update_bank") is not False))
        except ExamError as e:
            return Response({"detail": e.message, "code": e.code}, status=e.status)

    @action(detail=True, methods=["get"])
    def corrections(self, request, pk=None):
        """Every correction made to this exam's questions, newest first, with the students each one moved (staff of the subject)."""
        exam = self.get_object()
        if not _teaches(request.user, exam.subject_id):
            raise PermissionDenied()
        return Response(corrections.history(exam, full=request.query_params.get("full") == "1"))

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole])
    def grant(self, request, pk=None):
        """EXM-09 / BR-04: extra time or a retake for ONE student. Always audited with a reason."""
        exam = self.get_object()
        student = get_object_or_404(services.eligible_students(exam), pk=request.data.get("student_id"))
        kind, reason = request.data.get("kind"), (request.data.get("reason") or "").strip()
        if kind not in (ExamGrant.EXTRA_TIME, ExamGrant.RETAKE) or not reason:
            raise ValidationError({"detail": "Choose extra_time or retake, and give a reason."})
        if kind == ExamGrant.RETAKE:  # one student: same rules as everybody else (never two permissions, she is told, audited)
            r = grants.issue(exam, {"student_ids": [student.pk]}, {"kind": kind, "reason": reason}, request.user)
            return Response({"ok": True, "granted": r["granted"], "already_allowed": r["already_allowed"]})
        minutes = int(request.data.get("extra_minutes", 0)) if kind == ExamGrant.EXTRA_TIME else 0
        if kind == ExamGrant.EXTRA_TIME and not 1 <= minutes <= 240:
            raise ValidationError({"extra_minutes": "Extra time must be between 1 and 240 minutes."})
        grant = ExamGrant.objects.create(exam=exam, student=student, kind=kind, extra_minutes=minutes,
                                         reason=reason[:300], granted_by=request.user)
        live = exam.attempts.filter(student=student, status=Attempt.IN_PROGRESS).first()
        if kind == ExamGrant.EXTRA_TIME and live:  # power cut mid-exam: extend right now
            live.deadline_at += timedelta(minutes=minutes)
            live.save(update_fields=["deadline_at"])
            grant.used = True
            grant.save(update_fields=["used"])
        audit(request.user, f"exam.grant.{kind}", exam.pk, student=student.pk, minutes=minutes, reason=reason)
        return Response({"ok": True})

    @staticmethod
    def _student_ids(value, limit):
        if not isinstance(value, list) or not value:
            raise ValidationError({"student_ids": "Choose at least one student."})
        if len(value) > limit:
            raise ValidationError({"student_ids": f"Choose at most {limit} students at a time."})
        try:
            return sorted({int(i) for i in value})
        except (TypeError, ValueError):
            raise ValidationError({"student_ids": "Student ids must be numbers."})

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole], url_path="grant-retakes")
    def grant_retakes(self, request, pk=None):
        """Let several students sit this exam: ones who MISSED it (never started, even after the late-entry time), ones whose time
        ran out, and ones still writing (they can start again once they finish). Each student gets one retake permission, used the
        first time she starts. One reason for the whole batch, kept in the audit log. Safe to press twice: nobody gets two."""
        base = self.get_object()
        reason = (request.data.get("reason") or "").strip()
        if not reason:
            raise ValidationError({"reason": "Please give a reason (it is kept in the audit log)."})
        ids = self._student_ids(request.data.get("student_ids"), MAX_RETAKE_BATCH)
        now = timezone.now()
        services.sync_exam(base, now)
        with transaction.atomic():
            exam = Exam.objects.select_for_update().get(pk=base.pk)  # two administrators pressing together are handled one after the other
            if exam.status == Exam.DRAFT or not exam.start_at:
                raise ValidationError({"detail": "That exam has not been scheduled yet."})
            students = list(services.eligible_students(exam).filter(pk__in=ids))
            have = set(services.active_retakes(exam, now).filter(student__in=students).values_list("student_id", flat=True))
            latest = {}
            for a in exam.attempts.filter(student__in=students).order_by("attempt_no"):
                latest[a.student_id] = a.status
            new = [s for s in students if s.pk not in have]
            ExamGrant.objects.bulk_create([ExamGrant(exam=exam, student=s, kind=ExamGrant.RETAKE, reason=reason[:300], granted_by=request.user) for s in new])
            breakdown = {"never_started": sum(1 for s in new if s.pk not in latest),
                         "still_writing": sum(1 for s in new if latest.get(s.pk) == Attempt.IN_PROGRESS),
                         "finished": sum(1 for s in new if s.pk in latest and latest[s.pk] != Attempt.IN_PROGRESS)}
            if new:
                audit(request.user, "exam.grant.retake.bulk", exam.pk, count=len(new), usernames=[s.username for s in new][:MAX_RETAKE_BATCH],
                      reason=reason, **breakdown)
        if new:  # the permission is already saved: a failing notification must never undo it
            try:
                from notifications.services import notify_i18n
                notify_i18n([s.pk for s in new], "retake_allowed", "retake.title", "retake.body", {"title": exam.title},
                            key=f"retake:{exam.pk}:{int(now.timestamp())}", data={"exam_id": exam.pk})
            except Exception:
                logging.getLogger(__name__).exception("retake notification failed for exam %s", exam.pk)
        return Response({"ok": True, "requested": len(ids), "granted": len(new), "already_allowed": len(have),
                         "not_eligible": len(ids) - len(students), "breakdown": breakdown})

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole], url_path="revoke-retakes")
    def revoke_retakes(self, request, pk=None):
        """Take back retake permissions that were not used yet (a wrong click). A student who already started keeps her attempt."""
        exam = self.get_object()
        ids = self._student_ids(request.data.get("student_ids"), MAX_RETAKE_BATCH)
        n = grants.revoke(exam, request.user, student_ids=ids, kind=ExamGrant.RETAKE, action="exam.grant.retake.revoke")
        return Response({"ok": True, "revoked": n})

    # ---- the Retake & extra time screen (/staff/retakes/): everything below is exams/grants.py
    @action(detail=True, methods=["get"], permission_classes=[IsAdminRole], url_path="grants")
    def grants_list(self, request, pk=None):
        """Who holds a retake or extra time for this exam, with status (active / scheduled / expired / used / revoked)."""
        return Response(grants.listing(self.get_object(), request.query_params))

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole], url_path="grants/preview")
    def grants_preview(self, request, pk=None):
        """What giving it would do (who matches, who already has one, who is still writing). Writes nothing. Body: who{}, plus the conditions."""
        return Response(grants.preview(self.get_object(), request.data.get("who"), request.data, request.user))

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole], url_path="grants/issue")
    def grants_issue(self, request, pk=None):
        """Give a retake or extra time with conditions. Body: who{student_ids|class_ids|outcomes|below_percent|everyone}, kind, reason,
        available_from, expires_at, duration_minutes, extra_minutes, attempts_allowed, on_existing (skip|replace), notify."""
        return Response(grants.issue(self.get_object(), request.data.get("who"), request.data, request.user))

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole], url_path="grants/revoke")
    def grants_revoke(self, request, pk=None):
        """Take back permissions not used yet. Body: grant_ids (the rows ticked on the screen)."""
        ids = self._student_ids(request.data.get("grant_ids"), 2000)  # same checks as a list of students: a non-empty list of numbers
        return Response({"ok": True, "revoked": grants.revoke(self.get_object(), request.user, grant_ids=ids)})

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole], url_path="end-attempt")
    def end_attempt(self, request, pk=None):
        """Administrator ends ONE student's running attempt, live or after the exam closed (the Close button cannot: it needs a
        live exam). Body: student_id, mark ("submitted" | "time_over"), reason. Her answers so far are marked; the exam then
        publishes for everybody, hers included, as soon as nobody is still writing and the result delay has passed."""
        exam = self.get_object()
        services.sync_exam(exam)
        try:
            student_id = int(request.data.get("student_id"))
        except (TypeError, ValueError):
            raise ValidationError({"student_id": "Choose a student."})
        attempt = exam.attempts.filter(student_id=student_id, status=Attempt.IN_PROGRESS).order_by("-attempt_no").first()
        if attempt is None:
            raise ValidationError({"detail": "She is not writing this exam right now."})
        mark = request.data.get("mark") or "submitted"
        try:
            attempt = services.end_attempt(attempt.pk, request.user, mark, request.data.get("reason"))
        except ExamError as e:
            return _err(e)
        audit(request.user, "exam.attempt.end", exam.pk, student=student_id, mark=mark, reason=attempt.end_reason, attempt=attempt.pk)
        exam.refresh_from_db()
        services.sync_exam(exam)  # publishes now if everything else is already done
        exam.refresh_from_db()
        return Response({"ok": True, "exam_status": exam.status, "still_writing": exam.attempts.filter(status=Attempt.IN_PROGRESS).count()})

    @action(detail=True, methods=["get"])
    def monitor(self, request, pk=None):
        """ADM-06 / TCH-08: one exam. Admins get names, parent phones and per-student detail;
        teachers get counts and index numbers only."""
        exam = self.get_object()
        services.sync_exam(exam)
        return Response(_monitor_exam(exam, request.user, timezone.now(), online_ids()))

    @action(detail=False, methods=["get"], url_path="monitor-board")
    def monitor_board(self, request):
        """Live monitor, whole school in ONE request: every exam that is live now, plus anything that
        finished or was submitted in the last 24 h (so submitted exams never vanish from the board).
        Counts come from grouped queries, not per-row lookups, so it stays light."""
        now = timezone.now()
        try:
            days = max(1, min(int(request.query_params.get("days", 1)), 400))
        except ValueError:
            days = 1
        since = now - timedelta(days=days)
        exams = list(self.get_queryset().filter(
            Q(status=Exam.LIVE) | Q(end_at__gte=since, start_at__lte=now)
            | Q(status=Exam.SCHEDULED, start_at__gt=now, start_at__lte=now + timedelta(hours=3)))
            .select_related("subject").prefetch_related("classes").distinct().order_by("-start_at")[:60])
        for e in exams:
            services.sync_exam(e, now)
        online = online_ids()
        cache = {}
        board = [_monitor_exam(e, request.user, now, online, cache) for e in exams]
        board.sort(key=lambda d: (d["status"] != Exam.LIVE, d["status"] != Exam.SCHEDULED, -d["start_at_ts"]))
        totals = {"live_exams": sum(1 for d in board if d["status"] == Exam.LIVE),
                  "writing": sum(d["in_progress"] for d in board),
                  "submitted": sum(d["submitted"] for d in board)}
        # Send only what changed: the screen says which version of each exam it already holds (?known=12:ab12cd34,15:...),
        # and an exam whose version is the same comes back as a few bytes instead of every student again.
        known = {}
        for part in (request.query_params.get("known") or "").split(","):
            k, _, v = part.partition(":")
            if k.isdigit() and v:
                known[int(k)] = v
        out = []
        for d in board:
            h = _board_version(d)
            if known.get(d["exam_id"]) == h:
                out.append({"exam_id": d["exam_id"], "hash": h, "unchanged": True})
            else:
                d["hash"] = h
                out.append(d)
        return Response({"server_time": now.isoformat(), "exams": out, "totals": totals})


def _board_version(d):
    """A short fingerprint of one exam on the monitor board. The clock-driven numbers (server_time, seconds_left) are left out,
    because the screen counts those down itself; everything else (who is writing, online, locked, submitted) changes the fingerprint."""
    import hashlib, json as _json
    slim = {k: v for k, v in d.items() if k != "server_time"}
    if "in_progress_students" in slim:
        slim["in_progress_students"] = [{k: v for k, v in r.items() if k != "seconds_left"} for r in slim["in_progress_students"]]
    return hashlib.md5(_json.dumps(slim, sort_keys=True, default=str).encode()).hexdigest()[:12]


def _ts(obj, *names):
    """First timestamp field that exists on the attempt, as ISO text (the model may name it differently)."""
    for n in names:
        v = getattr(obj, n, None)
        if v:
            return v.isoformat()
    return None


def mask_phone(phone):
    """+255712345678 -> +255•••••678 : enough to recognise a number, not enough to copy it."""
    p = str(phone or "")
    digits = sum(c.isdigit() for c in p)
    if digits <= 6:
        return "•" * len(p)
    keep_head = p[:4] if p.startswith("+") else p[:0]
    return keep_head + "•" * max(3, len(p) - len(keep_head) - 3) + p[-3:]


def _parents(students, cache=None):
    """{student_id: [{id, name, phone (MASKED), relationship}]} from the Parents page (encrypted at rest).
    SECURITY: the live monitor polls every few seconds, so it never carries a full number. An administrator taps
    "Show number", which calls proctoring reveal-phone and is written to the audit log."""
    cache = {} if cache is None else cache
    out = {}
    try:
        from guardians.models import GuardianLink
        ids = [s.pk for s in students]
        for link in GuardianLink.objects.filter(student_id__in=ids).select_related("guardian").order_by("id"):
            g = link.guardian
            if g.pk not in cache:
                cache[g.pk] = {"id": g.pk, "name": g.name, "phone": mask_phone(g.phone), "relationship": g.relationship}
            out.setdefault(link.student_id, []).append(cache[g.pk])
    except Exception:
        logging.getLogger(__name__).exception("parent lookup failed")
    return out


def _monitor_exam(exam, user, now, online, cache=None):
    """Everything the monitor shows for one exam. Fixes: submitted students are always returned
    (all attempts, not only the live ones), and the exam stays visible after it closes."""
    is_admin = user.is_admin_role
    eligible_qs = services.eligible_students(exam).select_related("school_class")
    eligible = list(eligible_qs)
    by_id = {s.pk: s for s in eligible}
    attempts = list(exam.attempts.select_related("student", "student__school_class").order_by("attempt_no"))
    latest = {}
    for a in attempts:  # latest attempt per student decides her state
        latest[a.student_id] = a
        by_id.setdefault(a.student_id, a.student)
    live = [a for a in latest.values() if a.status == Attempt.IN_PROGRESS]
    done = [a for a in latest.values() if a.status != Attempt.IN_PROGRESS]
    data = {
        "exam_id": exam.pk, "title": exam.title, "subject": exam.subject.name, "status": exam.status,
        "classes": [str(c) for c in exam.classes.all()],
        "start_at": exam.start_at.isoformat() if exam.start_at else None,
        "end_at": exam.end_at.isoformat() if exam.end_at else None,
        "start_at_ts": exam.start_at.timestamp() if exam.start_at else 0,
        "duration_minutes": exam.duration_minutes or 0,
        "eligible": len(eligible), "in_progress": len(live), "submitted": len(done),
        "not_started": max(0, len(eligible) - len(latest)),
        "total_questions": exam.questions.filter(voided=False).count(), "server_time": now.isoformat(),
    }
    if not is_admin:
        return data
    data["proximity_alerts"] = exam.proximity_alerts.filter(active=True, acknowledged_at__isnull=True).count()
    flags = dict(AttemptEvent.objects.filter(attempt__exam=exam, kind="left_screen")
                 .values_list("attempt__student_id").annotate(n=Count("id")))
    left_now = dict(AttemptEvent.objects.filter(attempt__exam=exam, attempt__status=Attempt.IN_PROGRESS, kind="left_screen")
                    .values_list("attempt_id").annotate(n=Count("id")))  # exits per running attempt (the lock counts these)
    answered = dict(Answer.objects.filter(attempt__exam=exam, skipped=False).values_list("attempt_id").annotate(n=Count("id")))  # skipped questions do not count as answered
    parents = _parents(by_id.values(), cache)

    def row(a, extra=None):
        st = a.student
        r = {"id": st.pk, "name": f"{st.first_name} {st.last_name}".strip() or st.username,
             "class": str(st.school_class) if st.school_class_id else "", "index": st.index_number,
             "parents": parents.get(st.pk, []), "left_screen": flags.get(st.pk, 0),
             "answered": answered.get(a.pk, 0),
             "started_at": _ts(a, "started_at", "created_at", "start_at"),
             "attempt_no": a.attempt_no}
        r.update(extra or {})
        return r

    leave_cfg = SchoolSettings.load()
    data["leave_lock"] = {"enabled": bool(leave_cfg.leave_lock_enabled), "limit": int(leave_cfg.leave_lock_limit)}
    data["in_progress_students"] = sorted((row(a, {
        "seconds_left": max(0, int((a.deadline_at - now).total_seconds())),
        "deadline_ts": int(a.deadline_at.timestamp()),  # part of the version fingerprint: extra time or a changed deadline must reach the screen
        "online": a.student_id in online,
        "attempt_id": a.pk, "leaves_used": max(0, left_now.get(a.pk, 0) - a.leaves_forgiven),
        "locked": bool(a.screen_lock), "lock_reason": a.screen_lock or ""}) for a in live), key=lambda r: (r["class"], r["name"]))
    data["submitted_students"] = sorted((row(a, {
        "submitted_at": _ts(a, "submitted_at", "finished_at", "ended_at"),
        "auto_submitted": a.status == Attempt.AUTO_SUBMITTED,
        "ended_by_admin": bool(a.ended_by_id), "end_reason": a.end_reason,
        "completion": "full" if data["total_questions"] and answered.get(a.pk, 0) >= data["total_questions"] else "partial"})
        for a in done),
        key=lambda r: (r["class"], r["name"]))
    data["not_started_students"] = sorted((
        {"id": s.pk, "name": f"{s.first_name} {s.last_name}".strip() or s.username,
         "class": str(s.school_class) if s.school_class_id else "", "index": s.index_number,
         "parents": parents.get(s.pk, [])} for s in eligible if s.pk not in latest),
        key=lambda r: (r["class"], r["name"]))
    data["full"] = sum(1 for r in data["submitted_students"] if r["completion"] == "full")
    data["partial"] = len(data["submitted_students"]) - data["full"]
    data["online_now"] = sum(1 for a in live if a.student_id in online)
    data["connection_problems"] = [{"id": r["id"], "name": r["name"]}
                                   for r in data["in_progress_students"] if not r["online"]]
    data["screen_leave_flags"] = [{"student_id": k, "times_left_screen": v} for k, v in flags.items()]
    return data


# =============================================================== staff overview

@api_view(["GET"])
@permission_classes([IsStaffUser])
def staff_overview(request):
    """What is going on right now, in ONE request. Admins see the whole school (plus the audit trail and
    proximity alerts); teachers see only their own subjects and no student names."""
    from core.models import AuditLog

    now = timezone.now()
    u = request.user
    admin = u.is_admin_role
    exams = Exam.objects.all()
    if not admin:
        exams = exams.filter(subject__in=TeacherAssignment.objects.filter(teacher=u).values("subject"))
    exams = exams.select_related("subject", "submitted_by", "created_by").prefetch_related("classes")

    for e in exams.filter(status__in=[Exam.SCHEDULED, Exam.LIVE, Exam.CLOSED], start_at__isnull=False,
                          start_at__lte=now + timedelta(days=1), end_at__gte=now - timedelta(days=2)):
        services.sync_exam(e, now)  # status always follows the clock, even if cron is not running

    def brief(e, **extra):
        d = {"id": e.pk, "title": e.title, "subject": e.subject.name, "classes": [str(c) for c in e.classes.all()],
             "status": e.status, "start_at": e.start_at, "end_at": e.end_at, "duration_minutes": e.duration_minutes}
        d.update(extra)
        return d

    live = list(exams.filter(status=Exam.LIVE).order_by("end_at"))
    counts = {r["exam"]: r for r in Attempt.objects.filter(exam__in=live).values("exam").annotate(
        writing=Count("id", filter=Q(status=Attempt.IN_PROGRESS)), done=Count("id", filter=~Q(status=Attempt.IN_PROGRESS)))}
    live_rows = []
    for e in live:
        c = counts.get(e.pk, {})
        live_rows.append(brief(e, writing=c.get("writing", 0), submitted=c.get("done", 0),
                               eligible=services.eligible_students(e).count(), question_count=e.questions.filter(voided=False).count()))

    upcoming = [brief(e, question_count=e.questions.filter(voided=False).count())
                for e in exams.filter(status=Exam.SCHEDULED, start_at__gte=now).order_by("start_at")[:6]]

    pending_qs = exams.filter(status=Exam.DRAFT, submitted_at__isnull=False).order_by("-submitted_at")
    pending = [brief(e, submitted_at=e.submitted_at, submitted_by=_person(e.submitted_by),
                     question_count=e.questions.filter(voided=False).count()) for e in pending_qs[:8]]

    delay = SchoolSettings.load().result_delay_minutes
    awaiting = [brief(e, results_at=e.end_at + timedelta(minutes=delay) if e.end_at else None)
                for e in exams.filter(status=Exam.CLOSED).order_by("-end_at")[:5]]
    published = [brief(e) for e in exams.filter(status=Exam.PUBLISHED).order_by("-end_at")[:5]]

    attempts = Attempt.objects.filter(exam__in=exams)
    day_ago = now - timedelta(hours=24)
    totals = {
        "live_exams": len(live_rows),
        "writing_now": sum(r["writing"] for r in live_rows),
        "submitted_today": attempts.filter(submitted_at__gte=day_ago).count(),
        "scheduled": exams.filter(status=Exam.SCHEDULED).count(),
        "awaiting_scheduling": pending_qs.count(),
        "awaiting_results": exams.filter(status=Exam.CLOSED).count(),
        "drafts": exams.filter(status=Exam.DRAFT).count(),
    }
    out = {"server_time": now, "role": u.role, "totals": totals, "live": live_rows, "upcoming": upcoming,
           "pending_submissions": pending, "awaiting_results": awaiting, "recently_published": published}

    if admin:
        online = online_ids()
        totals["students_online"] = len(online)
        totals["students_total"] = User.objects.filter(role=User.Role.STUDENT, is_active=True, is_archived=False).count()
        totals["teachers_total"] = User.objects.filter(role=User.Role.TEACHER, is_active=True, is_archived=False).count()
        try:
            from proctoring.models import ProximityAlert
            totals["proximity_alerts"] = ProximityAlert.objects.filter(active=True, acknowledged_at__isnull=True).count()
        except Exception:  # the proctoring app is optional for the overview
            logging.getLogger(__name__).exception("proximity count failed")
            totals["proximity_alerts"] = 0
        out["recent_activity"] = [
            {"id": a.pk, "actor": _person(a.actor) if a.actor_id else "System", "action": a.action, "target": a.target,
             "class": str(a.actor.school_class) if a.actor_id and a.actor.school_class_id else "", "at": a.created_at}
            for a in AuditLog.objects.select_related("actor__school_class").order_by("-created_at")[:10]]
    return Response(out)
