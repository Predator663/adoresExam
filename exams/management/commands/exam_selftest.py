"""Sit an exam as dummy students and check that the marking, grading and answer key are right. Nothing is saved.

  python manage.py exam_selftest --exam 12                       (one exam, inside one school)
  python manage.py for_each_school exam_selftest --upcoming      (every exam that is scheduled or live: run it before exam day)
  python manage.py exam_selftest --exam 12 --seed 7              (the same seed repeats the same robot answers)
Exit code 1 when any check fails, so a deploy script or a daily job can stop and alert.
"""
from django.core.management.base import BaseCommand, CommandError

from exams import selftest
from exams.models import Exam


class Command(BaseCommand):
    help = "Self-test one exam (or every scheduled/live exam) with a robot student. Never saves anything."

    def add_arguments(self, parser):
        parser.add_argument("--exam", type=int, help="exam id")
        parser.add_argument("--upcoming", action="store_true", help="every scheduled or live exam")
        parser.add_argument("--seed", type=int)
        parser.add_argument("--verbose-rows", action="store_true")

    def handle(self, *args, **opts):
        from schools.guard import require_school
        require_school("exam_selftest")
        if opts["exam"]:
            exams = list(Exam.objects.filter(pk=opts["exam"]).select_related("subject"))
        elif opts["upcoming"]:
            exams = list(Exam.objects.filter(status__in=[Exam.SCHEDULED, Exam.LIVE]).select_related("subject"))
        else:
            raise CommandError("Say which exam: --exam ID, or --upcoming.")
        if not exams:
            self.stdout.write("No exam to test.")
            return
        failed = 0
        for e in exams:
            r = selftest.run_selftest(e, seed=opts["seed"])
            mark = self.style.SUCCESS("PASS") if r["ok"] else self.style.ERROR("FAIL")
            self.stdout.write(f"{mark} #{e.pk} {e.title} ({e.subject.name}): {r['exam']['questions']} questions, {r['exam']['total_marks']} marks, {r['seconds']}s, "
                              f"key errors {r.get('key_errors', 0)}, key warnings {r.get('key_warnings', 0)}")
            for s in r["scenarios"]:
                self.stdout.write(f"   {'ok ' if s['ok'] else 'BAD'} {s['label']}: {s.get('score', '-')}/{s.get('total', '-')} ({s.get('percent', '-')}%) {s.get('grade', '')}")
                for m in s["mismatches"][:8]:
                    self.stdout.write(self.style.ERROR(f"       {m}"))
            for k in r["key_audit"]:
                if k["level"] == "error":
                    self.stdout.write(self.style.ERROR(f"   key: question {k['number']}: {k['text']}"))
            failed += not r["ok"]
        if failed:
            raise CommandError(f"{failed} exam(s) failed the self-test.")
