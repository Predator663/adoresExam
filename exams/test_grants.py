"""Retake and extra time with conditions (exams/grants.py, the Retake & extra time screen). Run:  python manage.py test exams.test_grants"""
from datetime import timedelta

from django.contrib.auth.hashers import make_password
from django.utils import timezone

from academics.models import SchoolClass
from accounts.models import User
from core.models import AuditLog
from notifications.models import Notification
from . import services
from .models import Attempt, Exam, ExamGrant
from .services import ExamError
from .tests import Base


class GrantBase(Base):
    """A LIVE exam (started 2 minutes ago, inside the 10 minutes of late entry) for Form 1, with three students: amina, zawadi, third. Everything is done through the API like the screen does."""

    def setUp(self):
        super().setUp()
        now = timezone.now()
        self.exam.start_at, self.exam.end_at, self.exam.status = now - timedelta(minutes=2), now + timedelta(minutes=58), Exam.LIVE
        self.exam.save()
        self.third = User.objects.create(username="third", role="student", school_class=self.cls, password=make_password("pw-third-1"), index_number="S3")
        self.teacher = User.objects.create(username="teach", role="teacher", password=make_password("Teach-pass-1"))
        self.api = self.client_for(self.admin)

    def issue(self, who, **terms):
        terms.setdefault("reason", "was ill")
        return self.api.post(f"/api/exams/{self.exam.pk}/grants/issue/", {"who": who, **terms}, format="json")

    def preview(self, who, **terms):
        return self.api.post(f"/api/exams/{self.exam.pk}/grants/preview/", {"who": who, **terms}, format="json")

    def sit(self, student, answer, now=None):
        """The student sits and answers every question with `answer` ("b" is right, "a" is wrong); returns the finished attempt."""
        a = services.start_attempt(self.exam, student, now=now)
        for qid in a.order:
            services.submit_answer(a.pk, student, qid, answer, now=now)
        services.finalize_attempt(a.pk, now=now)
        a.refresh_from_db()
        return a

    def mine(self, student):
        return ExamGrant.objects.filter(exam=self.exam, student=student)


class ConditionTests(GrantBase):
    def test_a_retake_can_open_later_and_the_student_is_told_when(self):
        self.sit(self.amina, "b")
        now = timezone.now()
        opens = now + timedelta(hours=2)
        self.assertEqual(self.issue({"student_ids": [self.amina.pk]}, available_from=opens.isoformat()).status_code, 200)
        with self.assertRaises(ExamError) as e:
            services.start_attempt(self.exam, self.amina, now=now)
        self.assertEqual(e.exception.code, "retake_not_open")
        self.assertEqual(self.mine(self.amina).get().used, False)  # the refusal does not use it up
        self.assertEqual(services.start_attempt(self.exam, self.amina, now=now + timedelta(hours=2, minutes=1)).attempt_no, 2)
        n = Notification.objects.get(user=self.amina, kind="retake_allowed")
        self.assertIn("from", n.body)

    def test_a_retake_expires_but_a_sitting_already_started_is_never_cut(self):
        self.sit(self.amina, "b")
        now = timezone.now()
        self.issue({"student_ids": [self.amina.pk]}, expires_at=(now + timedelta(hours=1)).isoformat())
        with self.assertRaises(ExamError) as e:
            services.start_attempt(self.exam, self.amina, now=now + timedelta(hours=2))
        self.assertEqual(e.exception.code, "retake_expired")
        b = services.start_attempt(self.exam, self.amina, now=now + timedelta(minutes=30))  # started in time
        self.assertEqual(b.attempt_no, 2)
        self.assertEqual(services.start_attempt(self.exam, self.amina, now=now + timedelta(minutes=65)).pk, b.pk)  # past the expiry (60 min) but inside her 40 minutes: she resumes it

    def test_an_expired_permission_does_not_show_on_her_screen_and_does_not_block_a_new_one(self):
        now = timezone.now()
        ExamGrant.objects.create(exam=self.exam, student=self.amina, kind="retake", reason="old", granted_by=self.admin, expires_at=now - timedelta(minutes=1))
        self.sit(self.zawadi, "b")
        self.assertIsNone(services.pending_retake(self.exam, self.amina, now))
        self.assertEqual(self.issue({"student_ids": [self.amina.pk]}).json()["granted"], 1)  # not "already has one"
        self.assertIsNotNone(services.pending_retake(self.exam, self.amina, now))

    def test_own_length_and_extra_minutes(self):
        self.sit(self.amina, "b")
        self.issue({"student_ids": [self.amina.pk]}, duration_minutes=20, extra_minutes=5)
        now = timezone.now()
        b = services.start_attempt(self.exam, self.amina, now=now)
        self.assertAlmostEqual((b.deadline_at - now).total_seconds(), 25 * 60, delta=2)  # 20 + 5, not the exam's 40

    def test_one_permission_can_cover_two_sittings(self):
        self.sit(self.amina, "a")
        self.issue({"student_ids": [self.amina.pk]}, attempts_allowed=2)
        self.assertEqual(self.sit_again(self.amina).attempt_no, 2)
        self.assertEqual(self.mine(self.amina).get().used, False)  # one sitting still left
        self.assertEqual(self.sit_again(self.amina).attempt_no, 3)
        self.assertEqual(self.mine(self.amina).get().used, True)
        with self.assertRaises(ExamError) as e:
            services.start_attempt(self.exam, self.amina)
        self.assertEqual(e.exception.code, "already_taken")

    def sit_again(self, student):
        a = services.start_attempt(self.exam, student)
        services.finalize_attempt(a.pk)
        a.refresh_from_db()
        return a

    def test_a_default_retake_is_exactly_what_it_always_was(self):
        self.sit(self.amina, "b")
        self.issue({"student_ids": [self.amina.pk]})
        g = self.mine(self.amina).get()
        self.assertEqual((g.available_from, g.expires_at, g.duration_minutes, g.attempts_allowed, g.extra_minutes), (None, None, None, 1, 0))
        self.assertEqual(services.start_attempt(self.exam, self.amina).attempt_no, 2)
        g.refresh_from_db()
        self.assertEqual((g.used, g.uses), (True, 1))
        self.assertIsNotNone(g.used_at)

    def test_validation_of_the_conditions(self):
        who = {"student_ids": [self.amina.pk]}
        now = timezone.now()
        bad = [{"reason": ""}, {"reason": "ok"}, {"expires_at": (now - timedelta(hours=1)).isoformat()}, {"expires_at": "tomorrow"},
               {"available_from": (now + timedelta(hours=3)).isoformat(), "expires_at": (now + timedelta(hours=2)).isoformat()},
               {"duration_minutes": 2}, {"duration_minutes": 9999}, {"attempts_allowed": 9}, {"extra_minutes": -1}, {"kind": "gift"}, {"on_existing": "maybe"}]
        for terms in bad:
            terms = {"reason": "was ill", **terms}
            self.assertEqual(self.issue(who, **terms).status_code, 400, terms)
        self.assertEqual(ExamGrant.objects.count(), 0)


class WhoTests(GrantBase):
    def setUp(self):
        super().setUp()
        self.sit(self.amina, "a")  # 0%: failed
        self.sit(self.zawadi, "b")  # 100%: passed
        # `third` did not sit

    def names(self, r):
        return sorted(x["name"] for x in r.json()["sample"])

    def test_by_result_group(self):
        self.assertEqual(self.names(self.preview({"outcomes": ["not_started"]})), ["third"])
        self.assertEqual(self.names(self.preview({"outcomes": ["failed"]})), ["amina"])
        self.assertEqual(self.names(self.preview({"outcomes": ["submitted"]})), ["amina", "zawadi"])
        self.assertEqual(self.names(self.preview({"below_percent": 50})), ["amina"])
        self.assertEqual(self.names(self.preview({"outcomes": ["not_started"], "below_percent": 50})), ["amina", "third"])  # any of the groups

    def test_by_class_and_everyone_and_exact_students(self):
        other = SchoolClass.objects.create(name="Form 2", form_level=2)
        self.exam.classes.add(other)
        User.objects.create(username="stranger", role="student", school_class=other, password=make_password("pw-str-1"), index_number="S9")
        self.assertEqual(self.names(self.preview({"class_ids": [other.pk]})), ["stranger"])
        self.assertEqual(self.preview({"everyone": True}).json()["matched"], 4)
        r = self.preview({"student_ids": [self.amina.pk, self.admin.pk, 999999]}).json()  # an admin and a missing id are not students of this exam
        self.assertEqual((r["matched"], r["not_eligible"]), (1, 2))

    def test_nothing_chosen_is_refused_and_so_is_too_many(self):
        self.assertEqual(self.preview({}).status_code, 400)
        self.assertEqual(self.preview({"outcomes": ["flying"]}).status_code, 400)
        self.assertEqual(self.issue({"outcomes": ["failed"]}, reason="x" * 3).status_code, 200)
        self.assertEqual(self.issue({"outcomes": []}).status_code, 400)
        self.assertEqual(self.issue({"student_ids": list(range(1, 5002))}).status_code, 400)

    def test_preview_writes_nothing_and_says_what_would_happen(self):
        self.issue({"student_ids": [self.amina.pk]})  # amina already has a permission
        before = ExamGrant.objects.count()
        r = self.preview({"student_ids": [self.amina.pk, self.zawadi.pk, self.third.pk]}).json()
        self.assertEqual((r["will_get"], r["already_has"], r["will_replace"]), (2, 1, 0))
        r = self.preview({"student_ids": [self.amina.pk]}, on_existing="replace").json()
        self.assertEqual((r["will_get"], r["will_replace"]), (0, 1))
        self.assertEqual(ExamGrant.objects.count(), before)

    def test_replace_takes_the_old_one_back_and_keeps_the_history(self):
        self.issue({"student_ids": [self.amina.pk]})
        r = self.issue({"student_ids": [self.amina.pk]}, on_existing="replace", attempts_allowed=3).json()
        self.assertEqual((r["granted"], r["replaced"]), (1, 1))
        old, new = self.mine(self.amina).order_by("pk")
        self.assertIsNotNone(old.revoked_at)
        self.assertEqual((old.used, new.used, new.attempts_allowed), (True, False, 3))
        self.assertEqual(self.mine(self.amina).filter(used=False).count(), 1)  # never two usable permissions

    def test_pressing_twice_never_gives_two(self):
        self.assertEqual(self.issue({"outcomes": ["failed"]}).json()["granted"], 1)
        again = self.issue({"outcomes": ["failed"]}).json()
        self.assertEqual((again["granted"], again["already_allowed"]), (0, 1))
        self.assertEqual(self.mine(self.amina).count(), 1)


class ExtraTimeTests(GrantBase):
    def test_extra_time_reaches_a_student_writing_now_and_is_kept_for_the_others(self):
        writing = services.start_attempt(self.exam, self.zawadi)
        before = writing.deadline_at
        r = self.issue({"student_ids": [self.zawadi.pk, self.third.pk]}, kind="extra_time", extra_minutes=10).json()
        self.assertEqual(r["granted"], 2)
        writing.refresh_from_db()
        self.assertEqual(writing.deadline_at - before, timedelta(minutes=10))  # at once
        self.assertTrue(self.mine(self.zawadi).get().used)
        self.assertFalse(self.mine(self.third).get().used)  # kept for her start
        now = timezone.now()
        t = services.start_attempt(self.exam, self.third, now=now)
        self.assertAlmostEqual((t.deadline_at - now).total_seconds(), 50 * 60, delta=2)  # 40 + 10, limited by nothing here
        self.assertTrue(self.mine(self.third).get().used)

    def test_the_same_extra_time_pressed_twice_is_one_grant(self):
        self.issue({"student_ids": [self.third.pk]}, kind="extra_time", extra_minutes=10)
        again = self.issue({"student_ids": [self.third.pk]}, kind="extra_time", extra_minutes=10).json()
        self.assertEqual(again["granted"], 0)
        self.assertEqual(self.mine(self.third).count(), 1)
        self.assertEqual(self.issue({"student_ids": [self.third.pk]}, kind="extra_time", extra_minutes=15).json()["granted"], 1)  # different minutes: a real second grant

    def test_extra_minutes_are_required_and_limited(self):
        who = {"student_ids": [self.third.pk]}
        self.assertEqual(self.issue(who, kind="extra_time").status_code, 400)
        self.assertEqual(self.issue(who, kind="extra_time", extra_minutes=0).status_code, 400)
        self.assertEqual(self.issue(who, kind="extra_time", extra_minutes=241).status_code, 400)


class ListAndRevokeTests(GrantBase):
    def test_status_of_every_kind_of_permission(self):
        now = timezone.now()
        self.sit(self.amina, "a")
        mk = lambda s, **kw: ExamGrant.objects.create(exam=self.exam, student=s, kind="retake", reason="r", granted_by=self.admin, **kw)
        mk(self.amina)  # active
        mk(self.zawadi, available_from=now + timedelta(hours=1))  # scheduled
        mk(self.third, expires_at=now - timedelta(minutes=1))  # expired
        mk(self.admin, used=True)  # used (not a student: only the status matters here)
        mk(self.teacher, used=True, revoked_at=now)  # revoked
        d = self.api.get(f"/api/exams/{self.exam.pk}/grants/").json()
        self.assertEqual(d["summary"], {"active": 1, "scheduled": 1, "expired": 1, "used": 1, "revoked": 1, "total": 5})
        self.assertEqual([r["status"] for r in self.api.get(f"/api/exams/{self.exam.pk}/grants/?status=expired").json()["rows"]], ["expired"])
        self.assertEqual(len(self.api.get(f"/api/exams/{self.exam.pk}/grants/?q=amina").json()["rows"]), 1)

    def test_revoke_keeps_the_row_and_blocks_the_start(self):
        self.sit(self.amina, "a")
        self.sit(self.zawadi, "a")
        self.issue({"student_ids": [self.amina.pk, self.zawadi.pk]})
        services.start_attempt(self.exam, self.zawadi)  # used
        ids = list(ExamGrant.objects.filter(exam=self.exam).values_list("pk", flat=True))
        r = self.api.post(f"/api/exams/{self.exam.pk}/grants/revoke/", {"grant_ids": ids}, format="json").json()
        self.assertEqual(r["revoked"], 1)  # only the unused one
        g = self.mine(self.amina).get()
        self.assertEqual((g.used, g.revoked_by_id), (True, self.admin.pk))
        self.assertIsNotNone(g.revoked_at)
        with self.assertRaises(ExamError):
            services.start_attempt(self.exam, self.amina)
        self.assertEqual(Attempt.objects.filter(student=self.zawadi).count(), 2)  # her sitting is untouched
        self.assertTrue(AuditLog.objects.filter(action="exam.grant.revoke").exists())

    def test_audit_records_the_conditions(self):
        self.sit(self.amina, "b")
        self.sit(self.zawadi, "b")  # only `third` has not sat
        self.issue({"outcomes": ["not_started"]}, reason="Network was down", attempts_allowed=2, duration_minutes=30)
        log = AuditLog.objects.get(action="exam.grant.retake.bulk")
        self.assertEqual((log.detail["count"], log.detail["reason"], log.detail["usernames"]), (1, "Network was down", ["third"]))
        self.assertEqual((log.detail["conditions"]["attempts_allowed"], log.detail["conditions"]["duration_minutes"]), (2, 30))

    def test_only_administrators(self):
        for who in (self.amina, self.teacher):
            c = self.client_for(who)
            self.assertEqual(c.get(f"/api/exams/{self.exam.pk}/grants/").status_code, 403)
            for path in ("preview", "issue", "revoke"):
                r = c.post(f"/api/exams/{self.exam.pk}/grants/{path}/", {"who": {"everyone": True}, "reason": "x", "grant_ids": [1]}, format="json")
                self.assertEqual(r.status_code, 403, path)
        self.assertEqual(ExamGrant.objects.count(), 0)

    def test_the_old_single_student_grant_no_longer_gives_two(self):
        post = lambda: self.api.post(f"/api/exams/{self.exam.pk}/grant/", {"student_id": self.third.pk, "kind": "retake", "reason": "ill"}, format="json")
        self.assertEqual(post().status_code, 200)
        self.assertEqual(post().status_code, 200)
        self.assertEqual(self.mine(self.third).count(), 1)
        self.assertTrue(Notification.objects.filter(user=self.third, kind="retake_allowed").exists())  # and she is told, like the others
