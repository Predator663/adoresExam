"""Fill the question bank with ready-made practice questions (Forms 1-4), so students always have something to practise.

  python manage.py for_each_school seed_question_bank --dry-run      (see how many it would add, change nothing)
  python manage.py for_each_school seed_question_bank                (add them to every school)
  python manage.py seed_question_bank --subjects physics,biology     (inside one school; only these subjects)
  python manage.py seed_question_bank --per-subject 500 --forms 1,2  (smaller bank, only Forms 1 and 2)
  python manage.py for_each_school seed_question_bank --remove-seeded

Safe to run again: a question already in the bank (same subject + same wording) is skipped.
Questions are added as approved + practice-eligible and are never put in an exam by themselves.
Answers in Mathematics, Physics and Chemistry calculations are computed by the program; facts are hand-written tables.
"""
from django.core.management.base import BaseCommand, CommandError
from django.db.models import ProtectedError

from academics.models import Subject
from core.sanitize import clean_html
from questions import bank
from questions.models import Question
from questions.validation import validate_question

BATCH = 500


class Command(BaseCommand):
    help = "Add thousands of ready-made practice questions (Mathematics, Physics, Chemistry, Biology, Geography, Civics, Bible Knowledge)."

    def add_arguments(self, parser):
        parser.add_argument("--subjects", default="", help="comma list: mathematics,physics,chemistry,biology,geography,civics,bible (default all)")
        parser.add_argument("--per-subject", type=int, default=0, help="how many to generate per subject (default: 1000-3000 depending on subject)")
        parser.add_argument("--forms", default="1,2,3,4", help="which forms, e.g. 1,2")
        parser.add_argument("--seed", type=int, default=1, help="a different number gives a different set of numbers in calculations")
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--draft", action="store_true", help="add as drafts (not approved, not in practice) so teachers review first")
        parser.add_argument("--remove-seeded", action="store_true", help="delete (or archive, if an exam uses it) every question this command added")

    def handle(self, *args, **opts):
        from schools.guard import require_school
        require_school("seed_question_bank")
        if opts["remove_seeded"]:
            return self.remove(opts["dry_run"])
        keys = self.keys(opts["subjects"])
        forms = {int(x) for x in opts["forms"].split(",") if x.strip()}
        total_new = 0
        for key in keys:
            _, name, default = bank.SUBJECTS[key]
            target = opts["per_subject"] or default
            specs = [s for s in bank.build(key, target, opts["seed"]) if s["form"] in forms]
            subject = Subject.objects.filter(name__iexact=name).first()
            if subject is None and not opts["dry_run"]:
                subject = Subject.objects.create(name=name, language="en", practice_enabled=True)
            have = set(Question.objects.filter(subject=subject).values_list("prompt", flat=True)) if subject else set()
            batch, added, skipped = [], 0, 0
            for s in specs:
                prompt = clean_html(s["prompt"])  # same cleaning a teacher's typed question gets (so "<" and ">" are stored safely)
                content, answer = validate_question(s["qtype"], s["content"], s["answer"], prompt)
                if prompt in have:
                    skipped += 1
                    continue
                have.add(prompt)
                added += 1
                if opts["dry_run"]:
                    continue
                batch.append(Question(subject=subject, form_level=s["form"], topic=s["topic"][:120], subtopic=s["subtopic"][:120], difficulty=s["difficulty"], marks=s.get("marks", 1),
                                      language="en", qtype=s["qtype"], prompt=prompt, content=content, answer=answer, explanation=clean_html(s.get("explanation") or "") + bank.MARKER,
                                      status=Question.DRAFT if opts["draft"] else Question.APPROVED, practice_eligible=not opts["draft"], created_by=None))
                if len(batch) >= BATCH:
                    Question.objects.bulk_create(batch)
                    batch = []
            if batch:
                Question.objects.bulk_create(batch)
            total_new += added
            self.stdout.write(f"{name}: {'would add' if opts['dry_run'] else 'added'} {added}, already there {skipped}")
        self.stdout.write(f"{'(dry run: nothing saved) ' if opts['dry_run'] else ''}total {total_new}")

    def keys(self, text):
        if not text.strip():
            return list(bank.SUBJECTS)
        out = []
        for raw in text.split(","):
            k = raw.strip().lower()
            k = bank.ALIASES.get(k, k)
            if k not in bank.SUBJECTS:
                raise CommandError(f"Unknown subject '{raw}'. Use: {', '.join(bank.SUBJECTS)}")
            out.append(k)
        return out

    def remove(self, dry):
        qs = Question.objects.filter(created_by__isnull=True, explanation__endswith=bank.MARKER)
        n = qs.count()
        if dry:
            self.stdout.write(f"would remove {n} seeded question(s) (dry run)")
            return
        removed = archived = 0
        for q in qs.iterator():
            try:
                q.delete()
                removed += 1
            except ProtectedError:  # an exam already uses it: keep it, but take it out of practice
                Question.objects.filter(pk=q.pk).update(status=Question.ARCHIVED, practice_eligible=False)
                archived += 1
        self.stdout.write(f"removed {removed}, archived {archived} that exams use")
