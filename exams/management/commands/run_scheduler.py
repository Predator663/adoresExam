"""Closes exams, auto-submits overdue attempts and publishes results (exam end + delay).

Run every minute, e.g. a Render cron job:   python manage.py run_scheduler   (it visits EVERY active school itself)
or as a worker:                              python manage.py run_scheduler --loop 20
The API also performs the same work lazily on each request, so a missed cron run cannot
leak or withhold results; this command just keeps statuses and notifications timely."""
import time

from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone
from django_tenants.utils import get_public_schema_name, schema_context

from exams.models import Exam
from exams.services import sync_exam
from gamification.services import reward_pending
from gamification.tournaments import settle_due as settle_tournaments
from notifications.services import run_exam_notifications, run_streak_reminders


class Command(BaseCommand):
    help = "Advance exam statuses, auto-submit overdue attempts, publish results."

    def add_arguments(self, parser):
        parser.add_argument("--loop", type=int, default=0, help="Repeat every N seconds (0 = run once).")

    def handle(self, *args, **opts):
        while True:
            if connection.schema_name == get_public_schema_name():
                self._all_schools()
            else:  # already inside one school (for_each_school, or a single-school install)
                self._one_school()
            if not opts["loop"]:
                break
            time.sleep(opts["loop"])

    def _all_schools(self):
        """Every active school in turn. A broken school is reported and the others carry on."""
        from schools.models import School
        for s in School.objects.exclude(schema_name=get_public_schema_name()).filter(is_active=True).order_by("schema_name"):
            try:
                with schema_context(s.schema_name):
                    self._one_school(prefix=f"[{s.schema_name}] ")
            except Exception as e:
                self.stderr.write(f"!! {s.schema_name}: {type(e).__name__}: {e}")

    def _one_school(self, prefix=""):
        # No web request here, so the school's time zone is not active yet: streak days and reminders must follow the school's own clock.
        from core.models import SchoolSettings
        with timezone.override(SchoolSettings.load().timezone or None):
            self._one_school_now(prefix)

    def _one_school_now(self, prefix=""):
        w = lambda m: self.stdout.write(prefix + m)  # noqa: E731
        for exam in Exam.objects.exclude(status__in=[Exam.DRAFT, Exam.PUBLISHED]):
            before = exam.status
            sync_exam(exam)
            if exam.status != before:
                w(f"exam {exam.pk} '{exam.title}': {before} -> {exam.status}")
        sent = run_exam_notifications()  # reminders (1 day, 1 hour), exam start
        if sent:
            w(f"{sent} notification(s) created")
        streaks = run_streak_reminders()  # evening reminder for a streak that would break today
        if streaks:
            w(f"{streaks} streak reminder(s) created")
        rewarded = reward_pending()  # XP, streaks and badges for published results (BR-10)
        if rewarded:
            w(f"{rewarded} exam reward(s) processed")
        settled = settle_tournaments()  # tournaments whose deadline has passed: result, XP and badges
        if settled:
            w(f"{settled} tournament(s) settled")
