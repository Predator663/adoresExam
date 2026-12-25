"""Run this before every release: it refuses (exit code 1) while any school has an exam live or scheduled today (East Africa Time).

    python manage.py release_check            # in a deploy script:  python manage.py release_check && deploy
    python manage.py release_check --days 1   # also keep tomorrow clear (default 0 = today only)
    python manage.py release_check --force    # prints the list but lets the release go ahead

Why: a release restarts the server and makes every phone download the new app files in the middle of the exam, which costs data and can interrupt a student."""
from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django_tenants.utils import get_public_schema_name, schema_context

from exams.models import Exam
from schools.models import School


class Command(BaseCommand):
    help = "Fails while an exam is live or scheduled today, so a release does not land on an exam day."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=0, help="also keep this many days after today clear")
        parser.add_argument("--force", action="store_true", help="report only; never fail")

    def handle(self, *args, days=0, force=False, **opts):
        tz = timezone.get_current_timezone()
        today = timezone.localtime(timezone.now(), tz).date()
        start = timezone.make_aware(datetime.combine(today, time.min), tz)
        end = start + timedelta(days=1 + max(0, days))
        busy = []
        for s in School.objects.exclude(schema_name=get_public_schema_name()).filter(is_active=True).order_by("schema_name"):
            with schema_context(s.schema_name):
                rows = Exam.objects.exclude(status=Exam.DRAFT).filter(start_at__lt=end, end_at__gte=start).select_related("subject").order_by("start_at")
                for e in rows:
                    busy.append(f"{s.schema_name}: {e.title} ({e.subject.name}) {timezone.localtime(e.start_at, tz):%a %d %b %H:%M}, {e.status}")
        if not busy:
            self.stdout.write(self.style.SUCCESS("No exams today: safe to release."))
            return
        self.stdout.write(self.style.WARNING("Exams in the release window:\n  " + "\n  ".join(busy)))
        if force:
            self.stdout.write("--force given: continuing anyway.")
            return
        raise CommandError("Do not release now. Wait until the exams above have finished (or use --force).")
