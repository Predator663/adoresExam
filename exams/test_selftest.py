"""The exam self-test.  python manage.py test exams.test_selftest"""
from datetime import timedelta

from django.utils import timezone

from analytics.tests import AnalyticsBase
from exams import selftest
from exams.models import Answer, Attempt, Exam, ExamQuestion, Result
from exams.tests import mcq
from django.contrib.auth import get_user_model


def fill(answer="Dodoma"):
    return {"qtype": "fill_blank", "prompt": "Capital of Tanzania?", "marks": 2, "topic": "Geography", "explanation": "Dodoma is the capital.", "content": {"input": "text"},
            "answer": {"accepted": [answer], "numeric": None, "case_sensitive": False, "ignore_punct": False}}


def matching():
    return {"qtype": "matching", "prompt": "Match.", "marks": 3, "topic": "Geography", "explanation": "x",
            "content": {"left": [{"id": "l1", "text": "Kenya"}, {"id": "l2", "text": "Uganda"}, {"id": "l3", "text": "Rwanda"}], "right": [{"id": "r1", "text": "Nairobi"}, {"id": "r2", "text": "Kampala"}, {"id": "r3", "text": "Kigali"}]},
            "answer": {"pairs": {"l1": "r1", "l2": "r2", "l3": "r3"}, "partial": "per_pair"}}


class SelfTestTests(AnalyticsBase):
    def setUp(self):
        super().setUp()
        now = timezone.now()
        self.exam = Exam.objects.create(title="Mixed", subject=self.maths, start_at=now + timedelta(days=2), end_at=now + timedelta(days=2, hours=1), duration_minutes=40,
                                        status=Exam.SCHEDULED, partial_marks=True)
        self.exam.classes.add(self.cls_a)
        for i, payload in enumerate([mcq(), fill(), matching(), mcq(marks=1)], 1):
            ExamQuestion.objects.create(exam=self.exam, position=i, payload=payload)

    def test_a_healthy_exam_passes_every_check(self):
        r = selftest.run_selftest(self.exam, seed=3)
        self.assertTrue(r["ok"], r["problems"])
        self.assertEqual({s["key"] for s in r["scenarios"]}, {k for k, _ in selftest.SCENARIOS})
        full = next(s for s in r["scenarios"] if s["key"] == "all_correct")
        self.assertEqual((full["score"], full["percent"], full["grade"]), (8.0, 100.0, "A"))
        self.assertEqual(next(s for s in r["scenarios"] if s["key"] == "none")["score"], 0.0)

    def test_nothing_is_saved(self):
        before = (Exam.objects.count(), Attempt.objects.count(), Result.objects.count(), Answer.objects.count(), get_user_model().objects.count())
        selftest.run_selftest(self.exam, seed=1)
        self.assertEqual(before, (Exam.objects.count(), Attempt.objects.count(), Result.objects.count(), Answer.objects.count(), get_user_model().objects.count()))

    def test_a_broken_key_is_reported(self):
        ExamQuestion.objects.create(exam=self.exam, position=9, payload=mcq(correct="z"))  # the marked answer is not an option
        r = selftest.run_selftest(self.exam, seed=1)
        self.assertFalse(r["ok"])
        self.assertTrue(any("not one of the options" in k["text"] for k in r["key_audit"]))

    def test_voided_questions_are_left_out(self):
        ExamQuestion.objects.filter(exam=self.exam, position=4).update(voided=True)
        r = selftest.run_selftest(self.exam, seed=1)
        self.assertEqual(r["exam"]["total_marks"], 7.0)
        self.assertTrue(r["ok"], r["problems"])

    def test_negative_marking_is_followed(self):
        Exam.objects.filter(pk=self.exam.pk).update(negative_marking=True, negative_fraction=0.5)
        self.exam.refresh_from_db()
        self.assertTrue(selftest.run_selftest(self.exam, seed=2)["ok"])

    def test_only_admins_can_run_it(self):
        self.assertEqual(self.client_for(self.amina).post(f"/api/exams/{self.exam.pk}/self-test/", {}, format="json").status_code, 403)
        r = self.client_for(self.admin).post(f"/api/exams/{self.exam.pk}/self-test/", {"scenarios": ["all_correct"]}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["ok"])

    def test_the_independent_calculation_agrees_with_the_marking_code(self):
        from exams import marking
        rnd = __import__("random").Random(1)
        for payload in (mcq(), fill(), matching()):
            for resp in (selftest._right(payload), selftest._right(payload, True), selftest._wrong(payload, rnd), selftest._almost(payload, rnd), None):
                for partial in (True, False):
                    for neg in (True, False):
                        want = selftest.expected_marks(payload, resp, {"partial": partial, "negative": neg, "neg_fraction": .25})
                        got = marking.marks_for(payload, resp, partial=partial, negative=neg, negative_fraction=.25)
                        self.assertEqual(want, got, (payload["qtype"], resp, partial, neg))


class ManualTestTests(SelfTestTests):
    """An administrator answers the exam on screen. (Inherits the setup; the robot tests above run again, which is harmless.)"""

    def paper(self):
        r = self.client_for(self.admin).get(f"/api/exams/{self.exam.pk}/manual-test/")
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def test_the_paper_never_carries_an_answer(self):
        text = str(self.paper()).lower()
        self.assertEqual(len(self.paper()["questions"]), 4)
        for word in ("'correct'", "'accepted'", "'pairs'", "because 4", "dodoma is the capital"):
            self.assertNotIn(word, text)

    def test_right_answers_give_full_marks_and_wrong_ones_none(self):
        qs = {q.pk: q for q in self.exam.questions.all()}
        right = {str(pk): selftest._right(q.payload) for pk, q in qs.items()}
        r = self.client_for(self.admin).post(f"/api/exams/{self.exam.pk}/manual-test/", {"answers": right}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        body = r.json()
        self.assertEqual((body["result"]["score"], body["result"]["percent"], body["result"]["grade"], body["agrees"]), (8.0, 100.0, "A", True))
        self.assertTrue(all(row["state"] == "full" and row["key"] for row in body["rows"]))
        blank = self.client_for(self.admin).post(f"/api/exams/{self.exam.pk}/manual-test/", {"answers": {}}, format="json").json()
        self.assertEqual((blank["result"]["score"], blank["agrees"]), (0.0, True))

    def test_nothing_is_saved_and_students_cannot_use_it(self):
        before = (Exam.objects.count(), Attempt.objects.count(), Result.objects.count(), get_user_model().objects.count())
        self.client_for(self.admin).post(f"/api/exams/{self.exam.pk}/manual-test/", {"answers": {}}, format="json")
        self.assertEqual(before, (Exam.objects.count(), Attempt.objects.count(), Result.objects.count(), get_user_model().objects.count()))
        self.assertEqual(self.client_for(self.amina).get(f"/api/exams/{self.exam.pk}/manual-test/").status_code, 403)
