"""Exam-day rules in one place. Every function takes `now` so tests can control time, and
every decision uses the SERVER clock only (BR-03)."""
import logging
import random
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import User
from core import grading
from core.i18n import fmt_when, lang_of, t
from core.models import SchoolSettings
from core.tips import finish_tips
from . import marking, timing
from .models import Answer, Attempt, Exam, ExamGrant, ExamQuestion, Result
from .presenters import public_question

ANSWER_GRACE_SECONDS = 5  # network latency allowance for an answer sent right at the deadline
DEFAULT_WARNINGS = [10, 5, 1]


class ExamError(Exception):
    def __init__(self, message, status=400, code="error"):
        super().__init__(message)
        self.message, self.status, self.code = message, status, code


# ---------------------------------------------------------------- eligibility

def exams_for_student(student):
    q = Q(students=student)
    if student.school_class_id:
        q |= Q(classes=student.school_class_id)
    return Exam.objects.exclude(status=Exam.DRAFT).filter(q).distinct()


def eligible_students(exam):
    q = Q(pk__in=exam.students.values("pk"))
    if exam.classes.exists():
        q |= Q(school_class__in=exam.classes.all())
    return User.objects.filter(role=User.Role.STUDENT, is_active=True, is_archived=False).filter(q).distinct()


# ---------------------------------------------------------------- time rules

def late_entry_minutes(exam):
    return exam.late_entry_minutes if exam.late_entry_minutes is not None else SchoolSettings.load().late_entry_minutes


def release_time(attempt):
    """BR-06: results appear at (exam end, or this student's own deadline if later) + delay."""
    delay = SchoolSettings.load().result_delay_minutes
    if attempt.ended_by_id:  # an administrator ended it by hand: her unused extra time no longer holds her results back, she is released with everyone else
        return attempt.exam.end_at + timedelta(minutes=delay)
    return max(attempt.exam.end_at, attempt.deadline_at) + timedelta(minutes=delay)


def result_visible(attempt, now=None):
    now = now or timezone.now()
    return attempt.status != Attempt.IN_PROGRESS and now >= release_time(attempt)


def sync_exam(exam, now=None):
    """Advance the exam's status from the clock and auto-submit overdue attempts. Safe to call often;
    called by the scheduler command AND lazily by every request, so correctness never depends on cron."""
    now = now or timezone.now()
    if exam.status == Exam.DRAFT or not exam.start_at:
        return exam
    for a in exam.attempts.filter(status=Attempt.IN_PROGRESS, deadline_at__lte=now):
        finalize_attempt(a.pk, now, auto=True)
    if exam.status == Exam.PUBLISHED:
        return exam
    if now < exam.start_at:
        target = Exam.SCHEDULED
    elif now <= exam.end_at:
        target = Exam.LIVE
    else:
        target = Exam.CLOSED
        delay = SchoolSettings.load().result_delay_minutes
        if now >= exam.end_at + timedelta(minutes=delay) and not exam.attempts.filter(status=Attempt.IN_PROGRESS).exists():
            target = Exam.PUBLISHED
    if target != exam.status:
        # Conditional UPDATE: when hundreds of requests notice the change in the same second only one of them writes (and notifies).
        changed = Exam.objects.filter(pk=exam.pk).exclude(status=target).update(status=target)
        exam.status = target
        if changed and target == Exam.PUBLISHED:
            try:  # RES-02: a notification problem must never block publishing
                from notifications.services import results_ready

                results_ready(exam)
            except Exception:
                logging.getLogger(__name__).exception("results-ready notification failed for exam %s", exam.pk)
    return exam


# ---------------------------------------------------------------- marking

def compute_result(attempt, questions=None):
    """`questions`: the exam's questions, when the caller marks many attempts of one exam and has loaded them once."""
    exam = attempt.exam
    answers = {a.exam_question_id: a for a in attempt.answers.all()}
    score = total = 0.0
    topics, touched = {}, []
    for eq in (questions if questions is not None else exam.questions.all()):
        if eq.voided:  # EXM-08: a voided question counts for nobody
            continue
        p = eq.payload
        total += p["marks"]
        a = answers.get(eq.pk)
        got = 0.0
        if a and not a.skipped:
            got = marking.marks_for(
                p, a.response, partial=exam.partial_marks, negative=exam.negative_marking,
                negative_fraction=exam.negative_fraction,
            )
        if a:
            a.marks_awarded = got
            touched.append(a)
        score += got
        t = topics.setdefault(p.get("topic") or "General", [0.0, 0.0])
        t[0] += max(got, 0.0)
        t[1] += p["marks"]
    Answer.objects.bulk_update(touched, ["marks_awarded"])

    score, total = max(0.0, round(score, 2)), round(total, 2)
    percent = round(score / total * 100, 2) if total else 0.0
    existing = Result.objects.filter(attempt=attempt).first()
    scale = existing.scale_snapshot if existing else SchoolSettings.load().grade_scale  # GRD-04
    g = grading.grade_for(percent, scale)
    end = attempt.submitted_at or attempt.deadline_at
    result, _ = Result.objects.update_or_create(
        attempt=attempt,
        defaults=dict(
            exam=exam, student=attempt.student, score=score, total=total, percent=percent,
            grade=g["grade"], points=g["points"], passed=percent >= exam.pass_mark_percent,
            scale_snapshot=scale, time_taken_seconds=max(0, int((end - attempt.started_at).total_seconds())),
            topic_stats={k: [round(v[0], 2), round(v[1], 2)] for k, v in topics.items()},
        ),
    )
    return result


@transaction.atomic
def finalize_attempt(attempt_id, now=None, auto=False):
    """Submit + mark. Idempotent: a second call does nothing."""
    now = now or timezone.now()
    attempt = Attempt.objects.select_for_update().select_related("exam", "student").get(pk=attempt_id)
    if attempt.status != Attempt.IN_PROGRESS:
        return attempt
    attempt.submitted_at = min(now, attempt.deadline_at) if auto else now
    attempt.status = Attempt.AUTO_SUBMITTED if auto else Attempt.SUBMITTED
    attempt.save(update_fields=["submitted_at", "status"])
    compute_result(attempt)  # marked now, hidden until release_time (RES-01)
    return attempt


END_MARKS = {"submitted": Attempt.SUBMITTED, "time_over": Attempt.AUTO_SUBMITTED}


@transaction.atomic
def end_attempt(attempt_id, admin, mark="submitted", reason="", now=None):
    """An administrator ends ONE student's running attempt (for example a student with extra time who is still writing after the
    exam closed, or a student who must be stopped). Her answers so far are kept and marked, and she is recorded as
    `mark`: "submitted" or "time_over". The exam can then publish for everybody, hers included (sync_exam waits for running
    attempts, and release_time no longer waits for her unused extra time). Idempotent guard: an attempt that is already over is refused."""
    now = now or timezone.now()
    if mark not in END_MARKS:
        raise ExamError("Choose how to mark her: submitted or time_over.", 400, "bad_mark")
    reason = (reason or "").strip()
    if not reason:
        raise ExamError("Please give a reason.", 400, "reason_required")
    attempt = Attempt.objects.select_for_update().select_related("exam", "student").get(pk=attempt_id)
    if attempt.status != Attempt.IN_PROGRESS:
        raise ExamError("This attempt is already over.", 409, "already_over")
    attempt.status = END_MARKS[mark]
    attempt.submitted_at = now
    attempt.ended_by, attempt.end_reason = admin, reason[:300]
    attempt.screen_lock = ""  # a locked screen must not outlive the attempt
    attempt.save(update_fields=["status", "submitted_at", "ended_by", "end_reason", "screen_lock"])
    compute_result(attempt)
    return attempt


def recompute_exam_results(exam):
    paper = list(exam.questions.all())
    for a in exam.attempts.exclude(status=Attempt.IN_PROGRESS).select_related("exam", "student").prefetch_related("answers"):
        compute_result(a, paper)


# ---------------------------------------------------------------- starting

def _unexpired(qs, now):
    return qs.filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))


def _open_now(qs, now):
    """Permissions whose conditions allow a start right now: opened, and not expired."""
    return _unexpired(qs.filter(Q(available_from__isnull=True) | Q(available_from__lte=now)), now)


def active_retakes(exam, now=None):
    """Retake permissions of this exam that are still waiting to be used (not used up, not taken back, not expired), even ones that open later."""
    return _unexpired(ExamGrant.objects.filter(exam=exam, kind=ExamGrant.RETAKE, used=False), now or timezone.now())


def pending_retake(exam, student, now=None):
    """The oldest retake permission this student may use RIGHT NOW (opened, not expired, not used up, not taken back), or None."""
    qs = ExamGrant.objects.filter(exam=exam, student=student, kind=ExamGrant.RETAKE, used=False)
    return _open_now(qs, now or timezone.now()).order_by("created_at", "pk").first()


def retake_exam_ids(student, exams, now=None):
    """Which of `exams` this student may start now through a retake permission."""
    qs = ExamGrant.objects.filter(student=student, kind=ExamGrant.RETAKE, used=False, exam__in=exams)
    return set(_open_now(qs, now or timezone.now()).values_list("exam_id", flat=True))


def retake_hint(exam, student, now):
    """When a student has a retake permission she cannot use yet (or any more), say why in plain words: (message, code). Otherwise None."""
    qs = ExamGrant.objects.filter(exam=exam, student=student, kind=ExamGrant.RETAKE, used=False)
    later = _unexpired(qs.filter(available_from__gt=now), now).order_by("available_from").first()
    if later:
        return f"Your retake opens on {fmt_when(timezone.localtime(later.available_from))}. Please come back then.", "retake_not_open"
    if qs.filter(expires_at__lte=now).exists():
        return "Your retake permission has expired. Please contact your teacher.", "retake_expired"
    return None


def start_attempt(exam, student, now=None):
    now = now or timezone.now()
    sync_exam(exam, now)
    exam.refresh_from_db()
    if exam.status == Exam.DRAFT or not exam.start_at:
        raise ExamError("This exam is not open.", 404, "not_open")

    last = Attempt.objects.filter(exam=exam, student=student).order_by("-attempt_no").first()
    if last and last.status == Attempt.IN_PROGRESS:
        return last  # resume (EDAY-06); an overdue one was already auto-submitted by sync_exam

    # An unused retake grant is the administrator's permission to sit (again). It covers a student who finished or ran out of
    # time AND a student who never started and missed the late-entry window: she then gets the full duration (below).
    retake = pending_retake(exam, student, now)
    if last:
        if not retake:
            hint = retake_hint(exam, student, now)  # a permission that opens later, or has expired, is explained instead of a plain "no"
            if hint:
                raise ExamError(hint[0], 403, hint[1])
            raise ExamError("You have already taken this exam. Only an administrator can allow a retake.", 409, "already_taken")
    else:
        if now < exam.start_at:
            raise ExamError("This exam has not started yet.", 403, "too_early")  # permission never lets anyone in before the start
        if not retake and now > exam.start_at + timedelta(minutes=late_entry_minutes(exam)):
            hint = retake_hint(exam, student, now)
            if hint:
                raise ExamError(hint[0], 403, hint[1])
            raise ExamError("The late-entry period is over, so you can no longer start. Please contact your teacher.", 403, "too_late")

    question_ids = list(exam.questions.filter(voided=False).values_list("pk", flat=True))  # ids only: never load every question's JSON per student
    if not question_ids:
        raise ExamError("This exam has no questions yet.", 409, "empty")

    minutes = (retake.duration_minutes if retake and retake.duration_minutes else exam.duration_minutes)  # a retake may set its own length
    base = now + timedelta(minutes=minutes)
    if not retake:
        base = min(base, exam.end_at)  # a late starter loses time; none is added (EXM-04)
    extra = list(ExamGrant.objects.filter(exam=exam, student=student, kind=ExamGrant.EXTRA_TIME, used=False))
    deadline = base + timedelta(minutes=sum(g.extra_minutes for g in extra) + (retake.extra_minutes if retake else 0))

    seed = random.SystemRandom().randrange(1, 2**31)
    order = list(question_ids)
    if exam.shuffle_questions:
        random.Random(seed).shuffle(order)
    try:
        with transaction.atomic():
            attempt = Attempt.objects.create(
                exam=exam, student=student, attempt_no=(last.attempt_no + 1 if last else 1),
                started_at=now, deadline_at=deadline, order=order, seed=seed,
            )
            # Permissions are spent in the same transaction as the attempt, so a failed start never uses one up.
            for g in extra:
                g.used, g.used_at = True, now
                g.save(update_fields=["used", "used_at"])
            if retake:
                retake.uses += 1
                retake.used_at = now
                if retake.uses >= max(1, retake.attempts_allowed):  # a permission may cover several sittings
                    retake.used = True
                retake.save(update_fields=["uses", "used", "used_at"])
    except IntegrityError:  # double tap on START: return the attempt that won
        won = Attempt.objects.filter(exam=exam, student=student).order_by("-attempt_no").first()
        if won is None or (last and won.attempt_no == last.attempt_no):
            raise  # nothing was created: this is a real database error, not a double tap, so let it show in the log instead of hiding it
        return won
    return attempt


# ---------------------------------------------------------------- taking

def attempt_state(attempt, now=None):
    now = now or timezone.now()
    if attempt.status == Attempt.IN_PROGRESS and now >= attempt.deadline_at:
        attempt = finalize_attempt(attempt.pk, now, auto=True)
    exam = attempt.exam
    state = {
        "attempt_id": attempt.pk, "exam_id": exam.pk, "title": exam.title, "server_time": now,
        "deadline_at": attempt.deadline_at, "total_questions": len(attempt.order),
        "warnings": exam.time_warnings or DEFAULT_WARNINGS, "status": attempt.status,
    }
    if attempt.status != Attempt.IN_PROGRESS:
        lang = lang_of(attempt.student)  # English or Swahili, as the student chose (ACC-08)
        over = attempt.status == Attempt.AUTO_SUBMITTED
        results_at = release_time(attempt)
        state.update(
            finished=True, time_over=over, results_at=results_at,
            message=t("exam.done.ended" if attempt.ended_by_id else ("exam.done.timeover" if over else "exam.done.ok"), lang),
            results_note=t("exam.results_note", lang, when=fmt_when(timezone.localtime(results_at), lang)),
            tips=finish_tips(exam.subject.name, lang, attempt.pk),  # EDAY-09: rotating, subject-specific, motivational
        )
        return state
    idx = attempt.current_index
    if idx >= len(attempt.order):
        return attempt_state(finalize_attempt(attempt.pk, now), now)
    from proctoring import services as proctoring  # local import: proctoring imports exams.models
    reason = proctoring.lock_reason(exam.pk, attempt.student_id)  # close | leaves | manual: screen locked until an admin unlocks
    state["locked"], state["lock_reason"] = reason is not None, reason or ""
    state.update(
        finished=False, remaining_seconds=max(0, int((attempt.deadline_at - now).total_seconds())),
        index=idx + 1, can_skip=exam.allow_skip,
    )
    if reason is not None:
        # SECURITY: a locked student must not be able to read the question in the network tab / devtools. The text is
        # sent again by the next GET once an administrator unlocks her.
        # The question clock waits too: she must not lose the question's time while she cannot see it. It starts again on the unlock.
        if attempt.question_started_at is not None:
            Attempt.objects.filter(pk=attempt.pk, question_started_at__isnull=False).update(question_started_at=None)
        state["question"] = None
        return state
    eq = ExamQuestion.objects.get(pk=attempt.order[idx], exam=exam)
    limit = timing.limit_for(eq.payload)
    started = attempt.question_started_at
    if limit is None:  # no time limit on this question (the default): no clock
        state["question"] = public_question(eq, attempt.seed, exam.shuffle_options)
        state["question_limit_seconds"] = state["question_deadline_at"] = None
        return state
    if started is None:  # first time she can see this question: the question clock starts now (one conditional UPDATE, no row lock)
        Attempt.objects.filter(pk=attempt.pk, question_started_at__isnull=True).update(question_started_at=now)
        started = Attempt.objects.values_list("question_started_at", flat=True).get(pk=attempt.pk)
    elif now > started + timedelta(seconds=limit + timing.EXPIRE_GRACE):
        # She closed the app or stopped the page: the question's time ran out without an answer. Move on (see expire_overdue).
        return attempt_state(expire_overdue(attempt.pk, now), now)
    state["question"] = public_question(eq, attempt.seed, exam.shuffle_options)
    state["question_limit_seconds"] = limit
    state["question_deadline_at"] = started + timedelta(seconds=limit)
    return state


@transaction.atomic
def expire_overdue(attempt_id, now=None):
    """Questions whose time limit ran out while she was not answering (phone closed, page stopped) are recorded as timed out
    (no marks) and the exam moves on. The clock of each next question runs on from where the last one ended, so closing the app
    never buys extra time. If that was the last question, the exam is submitted."""
    now = now or timezone.now()
    attempt = Attempt.objects.select_for_update().select_related("exam").get(pk=attempt_id)
    if attempt.status != Attempt.IN_PROGRESS or attempt.question_started_at is None:
        return attempt
    order, idx, started = attempt.order, attempt.current_index, attempt.question_started_at
    payloads = {eq.pk: eq.payload for eq in ExamQuestion.objects.filter(pk__in=order[idx:])}
    while idx < len(order):
        limit = timing.limit_for(payloads.get(order[idx], {}))
        if limit is None:  # this question has no limit: she may take her time (the whole exam's time still counts)
            break
        end = started + timedelta(seconds=limit)
        if now <= end + timedelta(seconds=timing.EXPIRE_GRACE):
            break
        Answer.objects.get_or_create(attempt=attempt, exam_question_id=order[idx], defaults=dict(skipped=True, timed_out=True))
        idx, started = idx + 1, end
    attempt.current_index = idx
    attempt.question_started_at = started if idx < len(order) else None
    attempt.save(update_fields=["current_index", "question_started_at"])
    if idx >= len(order):
        return finalize_attempt(attempt.pk, now)
    return attempt


@transaction.atomic
def submit_answer(attempt_id, student, question_id, response, skip=False, now=None, timeout=False, at=None):
    now = now or timezone.now()
    attempt = Attempt.objects.select_for_update().select_related("exam").get(pk=attempt_id, student=student)
    if attempt.status != Attempt.IN_PROGRESS:
        raise ExamError("This exam has already been submitted.", 409, "submitted")
    if now >= attempt.deadline_at + timedelta(seconds=ANSWER_GRACE_SECONDS):
        raise ExamError("Time is over.", 409, "time_over")
    idx = attempt.current_index
    if idx >= len(attempt.order):
        return attempt
    from proctoring import services as proctoring
    reason = proctoring.lock_reason(attempt.exam_id, student.pk)
    if reason:  # the clock keeps running; the app keeps the answer and re-sends after the unlock
        why = {"leaves": "you left the exam screen too many times", "manual": "an administrator locked it"}.get(reason, "you are sitting too close to another student")
        raise ExamError(f"Your exam is locked because {why}. Wait for the invigilator to unlock it.", 423, "locked")
    if question_id != attempt.order[idx]:
        if question_id in attempt.order[:idx]:
            return attempt  # a repeated send from the offline queue: already saved, ignore (BR-05)
        raise ExamError("That is not the current question.", 409, "out_of_order")
    # The question's own time limit (the phone stops at zero and sends what she has with timeout=true; the server decides).
    late = False
    limit = timing.limit_for(ExamQuestion.objects.only("payload").get(pk=question_id).payload) if attempt.question_started_at is not None else None
    if limit is not None:
        arrived = now
        if at:  # the phone's own reading of when she answered (an answer waiting offline must not be late just because the network was down)
            try:
                from datetime import datetime, timezone as dt_tz
                said = datetime.fromtimestamp(float(at) / 1000.0, tz=dt_tz.utc)
                if attempt.question_started_at - timedelta(seconds=5) <= said <= now:
                    arrived = said
            except (TypeError, ValueError, OverflowError, OSError):
                pass
        late = arrived > attempt.question_started_at + timedelta(seconds=limit + timing.ANSWER_GRACE)
    empty = response in (None, "", [], {})
    if late or (timeout and (skip or empty)):
        # Too late, or time ran out with nothing to send: recorded as timed out (no marks); the answer that came too late is not used.
        Answer.objects.create(attempt=attempt, exam_question_id=question_id, skipped=True, timed_out=True)
    elif skip:
        if not attempt.exam.allow_skip:
            raise ExamError("Skipping is not allowed in this exam.", 400, "no_skip")
        Answer.objects.create(attempt=attempt, exam_question_id=question_id, skipped=True)
    else:
        if empty:
            raise ExamError("Please choose or write an answer first.", 400, "empty_answer")
        if len(str(response)) > 5000:
            raise ExamError("That answer is too long.", 400, "too_long")
        Answer.objects.create(attempt=attempt, exam_question_id=question_id, response=response)
    attempt.current_index = idx + 1
    attempt.question_started_at = None  # the next question's clock starts when she first sees it
    attempt.save(update_fields=["current_index", "question_started_at"])
    if attempt.current_index >= len(attempt.order):
        finalize_attempt(attempt.pk, now)
    return attempt
