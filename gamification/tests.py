"""Phase 3 tests: XP, streaks, badges, review, practice, leaderboard, settings.
Run:  python manage.py test gamification
(The pure rules are also tested without Django in gamification/test_rules.py.)"""
from datetime import timedelta

from django.utils import timezone

from analytics.tests import AnalyticsBase
from core.models import SchoolSettings
from exams.models import Exam, ExamQuestion
from exams.tests import mcq
from questions.models import Question
from . import services
from .models import ActivityDay, BadgeAward, ExamRewardMark, PracticeSession, XPEvent


def practice_question(subject, topic="Algebra", form_level=1, eligible=True, difficulty="easy"):
    m = mcq()
    return Question.objects.create(subject=subject, form_level=form_level, topic=topic, difficulty=difficulty, marks=1,
                                   qtype="mcq_single", prompt="2+2?", content=m["content"], answer={"correct": "b"},
                                   explanation="Because 4.", status=Question.APPROVED, practice_eligible=eligible)


class ExamRewardTests(AnalyticsBase):
    def setUp(self):
        super().setUp()
        self.exam, self.attempts = self.make_exam(self.maths, picks={self.amina: ["b", "b"], self.zawadi: ["a", "a"]})
        self.aid = self.attempts[self.amina.pk].pk

    def test_result_page_pays_xp_and_badges_once(self):
        c = self.client_for(self.amina)
        d = c.get(f"/api/results/{self.aid}/").json()
        kinds = {x["kind"]: x["points"] for x in d["rewards"]["xp"]}
        self.assertEqual(kinds, {"submit": 50, "early": 10, "score": 100, "perfect": 100})  # SRS 5.1
        self.assertEqual(d["rewards"]["xp_total"], 260)
        self.assertEqual({b["code"] for b in d["rewards"]["badges"]}, {"first_steps", "perfect_score", "steady_pace", "subject_star", "ace_student", "season_regular"})  # 100% is also the top grade (SRS 5.4)
        c.get(f"/api/results/{self.aid}/")  # opening it again pays nothing more
        self.assertEqual(services.total_xp(self.amina), 260)
        self.assertEqual(ExamRewardMark.objects.filter(user=self.amina).count(), 1)

    def test_home_summary_shows_xp_level_streak_and_badges(self):
        d = self.client_for(self.amina).get("/api/gamification/me/").json()  # also processes pending rewards
        self.assertEqual((d["xp"], d["level"]["level"], d["level"]["name"]), (260, 2, "Learner"))
        self.assertEqual(d["streak"]["current"], 1)
        self.assertEqual(len(d["recent_badges"]), 3)
        self.assertEqual(d["level_up"]["to"], 2)
        self.client_for(self.amina).post("/api/gamification/ack/")
        self.assertIsNone(self.client_for(self.amina).get("/api/gamification/me/").json()["level_up"])

    def test_no_rewards_before_results_are_visible(self):  # BR-10
        s = SchoolSettings.load()
        s.result_delay_minutes = 600
        s.save()
        self.assertEqual(services.reward_pending_for(self.amina), 0)
        self.assertEqual(services.total_xp(self.amina), 0)

    def test_failing_student_still_gets_effort_xp_and_nothing_negative(self):
        services.reward_pending_for(self.zawadi)
        self.assertEqual(services.total_xp(self.zawadi), 60)  # submit 50 + finish early 10, 0 percent
        self.assertFalse(BadgeAward.objects.filter(user=self.zawadi, code="perfect_score").exists())

    def test_scheduler_batch_is_idempotent_and_marks_never_change(self):
        from exams.models import Result
        before = list(Result.objects.values_list("score", flat=True).order_by("pk"))
        self.assertEqual(services.reward_pending(), 2)
        self.assertEqual(services.reward_pending(), 0)
        self.assertEqual(list(Result.objects.values_list("score", flat=True).order_by("pk")), before)  # BR-10

    def test_improvement_xp_needs_a_previous_exam(self):
        self.end = self.start - timedelta(hours=1)
        self.start = self.end - timedelta(hours=1)
        self.make_exam(self.maths, "Earlier", picks={self.amina: ["b", "a"]})  # 50 percent, earlier
        services.reward_pending_for(self.amina)
        self.assertTrue(XPEvent.objects.filter(user=self.amina, kind="improve").exists())  # 100 beat 50

    def test_streak_milestone_xp(self):
        cfg = services.config()
        today = timezone.localdate()
        for i in range(3):
            ActivityDay.objects.create(user=self.amina, day=today - timedelta(days=i), source="practice")
        services.sync_streak(self.amina, cfg)
        self.assertEqual(XPEvent.objects.get(user=self.amina, kind="streak").points, 15)
        services.sync_streak(self.amina, cfg)
        self.assertEqual(XPEvent.objects.filter(user=self.amina, kind="streak").count(), 1)

    def test_all_gamification_is_private(self):
        r = self.client_for(self.zawadi).get(f"/api/results/{self.aid}/")
        self.assertEqual(r.status_code, 404)
        r = self.client_for(self.zawadi).post(f"/api/results/{self.aid}/review/seen/", {"numbers": [1]}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(self.client_for(self.teacher).get("/api/gamification/me/").status_code, 403)


class ReviewTests(AnalyticsBase):
    def test_reviewing_every_wrong_answer_pays_once(self):
        exam, att = self.make_exam(self.maths, picks={self.amina: ["b", "a"]})  # question 2 is wrong
        a = att[self.amina.pk]
        c = self.client_for(self.amina)
        c.get(f"/api/results/{a.pk}/")
        info = c.get(f"/api/results/{a.pk}/review/seen/").json()
        self.assertEqual((info["wrong"], info["completed"]), ([2], False))
        r = c.post(f"/api/results/{a.pk}/review/seen/", {"numbers": [1]}, format="json").json()
        self.assertFalse(r["completed"])
        r = c.post(f"/api/results/{a.pk}/review/seen/", {"numbers": [2]}, format="json").json()
        self.assertEqual((r["completed"], r["xp_awarded"]), (True, 10))
        r = c.post(f"/api/results/{a.pk}/review/seen/", {"numbers": [2]}, format="json").json()
        self.assertEqual(r["xp_awarded"], 0)
        self.assertTrue(BadgeAward.objects.filter(user=self.amina, code="mistake_master").exists())

    def test_perfect_paper_has_nothing_to_review(self):
        exam, att = self.make_exam(self.maths, picks={self.amina: ["b", "b"]})
        r = self.client_for(self.amina).get(f"/api/results/{att[self.amina.pk].pk}/review/seen/").json()
        self.assertTrue(r["all_correct"])


class PracticeTests(AnalyticsBase):
    def setUp(self):
        super().setUp()
        self.qs = [practice_question(self.maths) for _ in range(6)]
        self.c = self.client_for(self.amina)

    def run_quiz(self, answer="b"):
        state = self.c.post("/api/practice/start/", {"subject_id": self.maths.pk, "count": 5}, format="json").json()
        sid = state["session_id"]
        while not state["finished"]:
            q = state["question"]
            self.assertNotIn("answer", q)  # the answer never travels with the question
            out = self.c.post(f"/api/practice/{sid}/answer/", {"question_id": q["id"], "response": answer}, format="json").json()
            state = out["next"]
        return sid, state, out

    def test_quiz_gives_instant_feedback_xp_and_a_learning_day(self):
        sid, state, last = self.run_quiz("b")
        self.assertTrue(last["feedback"]["correct"])
        self.assertEqual(last["feedback"]["explanation"], "Because 4.")
        self.assertEqual((state["summary"]["fully_correct"], state["summary"]["xp_earned"]), (5, 20))
        self.assertEqual(services.total_xp(self.amina), 20)
        self.assertTrue(ActivityDay.objects.filter(user=self.amina, day=timezone.localdate(), source="practice").exists())

    def test_smart_mode_adapts_difficulty_without_repeating_or_leaking(self):
        for d in ("easy", "medium", "hard"):
            for _ in range(6):
                practice_question(self.maths, topic="Geometry", difficulty=d)
        rank = {"easy": 0, "medium": 1, "hard": 2}

        def play(answer):
            state = self.c.post("/api/practice/start/", {"subject_id": self.maths.pk, "count": 10, "adaptive": True}, format="json").json()
            sid, ids, levels = state["session_id"], [], []
            while not state["finished"]:
                q = state["question"]
                self.assertNotIn("answer", q)
                ids.append(q["id"]); levels.append(rank[state["adaptive"]["difficulty"]])
                state = self.c.post(f"/api/practice/{sid}/answer/", {"question_id": q["id"], "response": answer}, format="json").json()["next"]
            return ids, levels

        ids_up, up = play("b")      # always right
        ids_down, down = play("a")  # always wrong
        for ids in (ids_up, ids_down):
            self.assertEqual((len(ids), len(set(ids))), (10, 10))  # ten different questions
        self.assertGreater(sum(up[5:]), sum(down[5:]))  # the strong run ends up on harder questions than the struggling one

    def test_normal_quiz_is_unchanged_by_smart_mode_code(self):
        state = self.c.post("/api/practice/start/", {"subject_id": self.maths.pk, "count": 5}, format="json").json()
        self.assertNotIn("adaptive", state)
        self.assertEqual(PracticeSession.objects.get(pk=state["session_id"]).adaptive, {})

    def test_wrong_answers_still_earn_effort_xp_and_never_touch_results(self):
        from exams.models import Result
        _, state, last = self.run_quiz("a")
        self.assertFalse(last["feedback"]["correct"])
        self.assertEqual(state["summary"]["xp_earned"], 20)
        self.assertEqual(Result.objects.count(), 0)

    def test_finishing_a_quiz_reports_what_to_celebrate(self):
        _, _, last = self.run_quiz("b")  # five right answers
        r = last["rewards"]
        self.assertEqual(r["streak"]["current"], 1)
        self.assertIsNone(r["level_up"])
        self.assertIn("flawless", {b["code"] for b in r["badges"]})
        self.assertIn("sharpshooter", {b["code"] for b in r["badges"]})  # 5 correct in a row

    def test_practice_badges_count_quizzes_subjects_and_runs(self):
        self.run_quiz("b")
        m = services.compute_metrics(self.amina, services.config())
        self.assertEqual((m["practice_quizzes"], m["questions_answered"], m["flawless_quizzes"], m["strong_quizzes"], m["answer_run"], m["practice_subjects"]),
                         (1, 5, 1, 1, 5, 1))
        self.run_quiz("a")  # a wrong quiz breaks the run but never lowers a badge
        m = services.compute_metrics(self.amina, services.config())
        self.assertEqual((m["flawless_quizzes"], m["answer_run"], m["questions_answered"]), (1, 5, 10))

    def test_subjects_show_her_own_progress_and_the_overview_the_next_badge(self):
        self.run_quiz("b")
        row = next(r for r in self.c.get("/api/practice/subjects/").json() if r["id"] == self.maths.pk)
        self.assertEqual((row["stats"]["quizzes"], row["stats"]["best_percent"], row["in_progress"]), (1, 100, None))
        o = self.c.get("/api/practice/overview/").json()
        self.assertEqual((o["quizzes_today"], o["total_quizzes"], o["xp_per_quiz"]), (1, 1, 20))
        self.assertTrue(o["next_badge"]["progress"] < o["next_badge"]["target"])
        self.assertEqual(self.client_for(self.teacher).get("/api/practice/overview/").status_code, 403)

    def test_daily_xp_limit(self):
        s = services.GamificationSettings.load()
        s.practice_daily_xp_quizzes = 1
        s.save()
        self.run_quiz()
        _, state, _ = self.run_quiz()
        self.assertEqual(state["summary"]["xp_earned"], 0)
        self.assertEqual(services.total_xp(self.amina), 20)

    def test_questions_reserved_for_an_unpublished_exam_are_never_offered(self):
        exam = Exam.objects.create(title="Upcoming", subject=self.maths, status=Exam.DRAFT)
        ExamQuestion.objects.create(exam=exam, position=1, source=self.qs[0], payload=mcq())
        pool = services.practice_pool(self.amina, self.maths)
        self.assertEqual(pool.count(), 5)
        self.assertNotIn(self.qs[0].pk, set(pool.values_list("pk", flat=True)))

    def test_needs_five_questions_form_match_and_switch(self):
        practice_question(self.maths, eligible=False)
        Question.objects.filter(pk=self.qs[0].pk).update(practice_eligible=False)  # 5 left
        Question.objects.filter(pk=self.qs[1].pk).update(form_level=2)             # wrong form: 4 left
        r = self.c.post("/api/practice/start/", {"subject_id": self.maths.pk}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "not_enough"))
        Question.objects.filter(pk=self.qs[1].pk).update(form_level=1)
        t = self.client_for(self.teacher).post(f"/api/practice/subjects/{self.maths.pk}/toggle/", {"enabled": False}, format="json")
        self.assertEqual(t.status_code, 200)
        r = self.c.post("/api/practice/start/", {"subject_id": self.maths.pk}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (403, "practice_off"))

    def test_teacher_cannot_switch_another_subject_and_students_cannot_switch(self):
        r = self.client_for(self.teacher).post(f"/api/practice/subjects/{self.english.pk}/toggle/", {"enabled": False}, format="json")
        self.assertEqual(r.status_code, 403)
        r = self.c.post(f"/api/practice/subjects/{self.maths.pk}/toggle/", {"enabled": False}, format="json")
        self.assertEqual(r.status_code, 403)

    def test_cannot_open_someone_elses_quiz_and_resend_is_safe(self):
        sid, state, _ = self.run_quiz()
        self.assertEqual(self.client_for(self.zawadi).get(f"/api/practice/{sid}/").status_code, 404)
        self.assertEqual(self.c.post(f"/api/practice/{sid}/answer/", {"question_id": 1, "response": "b"}, format="json").status_code, 409)

    def test_resume_unfinished_quiz(self):
        a = self.c.post("/api/practice/start/", {"subject_id": self.maths.pk}, format="json").json()
        b = self.c.post("/api/practice/start/", {"subject_id": self.maths.pk}, format="json").json()
        self.assertEqual(a["session_id"], b["session_id"])
        self.assertEqual(PracticeSession.objects.count(), 1)

    def test_bulk_mark_eligible_respects_teacher_subjects(self):
        other = practice_question(self.english, eligible=False)
        t = self.client_for(self.teacher)
        r = t.post("/api/practice/mark-eligible/", {"question_ids": [other.pk], "eligible": True}, format="json").json()
        self.assertEqual(r["updated"], 0)
        r = self.client_for(self.admin).post("/api/practice/mark-eligible/", {"question_ids": [other.pk], "eligible": True}, format="json").json()
        self.assertEqual(r["updated"], 1)

    def test_short_own_form_is_topped_up_from_lower_forms_never_higher(self):
        cls = self.amina.school_class
        cls.form_level = 2
        cls.save()
        higher = practice_question(self.maths, form_level=3)
        ids = set(services.practice_pool(self.amina, self.maths).values_list("pk", flat=True))
        self.assertEqual(ids, {q.pk for q in self.qs})  # her own form has none, so the Form 1 questions are used
        self.assertNotIn(higher.pk, ids)

    def test_subject_list_says_why_it_cannot_start_and_teacher_can_enable_a_whole_subject(self):
        Question.objects.filter(pk__in=[q.pk for q in self.qs]).update(practice_eligible=False)

        def row():
            return next(r for r in self.c.get("/api/practice/subjects/").json() if r["id"] == self.maths.pk)

        self.assertEqual((row()["can_start"], row()["reason"]), (False, "not_shared"))
        r = self.client_for(self.teacher).post("/api/practice/mark-eligible/", {"subject_id": self.maths.pk, "eligible": True},
                                              format="json").json()
        self.assertEqual(r["updated"], 6)
        self.assertEqual((row()["can_start"], row()["reason"]), (True, ""))
        other = self.client_for(self.teacher).post("/api/practice/mark-eligible/", {"subject_id": self.english.pk, "eligible": True},
                                                  format="json").json()
        self.assertEqual(other["updated"], 0)  # not her subject

    def test_offline_pack_carries_answers_for_local_marking_and_needs_enough_questions(self):
        d = self.c.get(f"/api/practice/pack/{self.maths.pk}/").json()
        self.assertEqual(d["count"], 6)
        self.assertEqual(d["questions"][0]["answer"], {"correct": "b"})
        self.assertTrue(d["expires_at"] > d["created_at"])
        head = self.c.get(f"/api/practice/pack/{self.maths.pk}/?limit=0").json()  # heading only, for true progress
        self.assertEqual((head["count"], head["questions"]), (6, []))
        got = []
        for off in (0, 4):
            got += self.c.get(f"/api/practice/pack/{self.maths.pk}/?seed={head['seed']}&offset={off}&limit=4").json()["questions"]
        self.assertEqual(sorted(q["id"] for q in got), sorted(q.pk for q in self.qs))  # batches add up to the whole pack, once each
        Question.objects.filter(pk__in=[q.pk for q in self.qs[:2]]).update(practice_eligible=False)
        r = self.c.get(f"/api/practice/pack/{self.maths.pk}/")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "not_enough"))


class LeaderboardTests(AnalyticsBase):
    def setUp(self):
        super().setUp()
        self.cls_a_mate = type(self.amina).objects.create(username="neema", first_name="Neema", last_name="Juma", role="student",
                                                         school_class=self.cls_a, index_number="S3")
        services.award_xp(self.amina, "practice", 40, "t1")
        services.award_xp(self.cls_a_mate, "practice", 70, "t2")
        services.award_xp(self.zawadi, "practice", 999, "t3")  # other class: never shown to Amina

    def enable(self, on=True):
        s = SchoolSettings.load()
        s.leaderboard_enabled = on
        s.save()

    def test_off_by_default(self):
        self.assertFalse(self.client_for(self.amina).get("/api/gamification/leaderboard/").json()["enabled"])

    def test_class_only_xp_only_and_names_not_ids(self):
        self.enable()
        d = self.client_for(self.amina).get("/api/gamification/leaderboard/").json()
        self.assertEqual([(e["rank"], e["name"], e["xp"]) for e in d["entries"]], [(1, "Neema J.", 70), (2, "Amina T.", 40)])
        self.assertEqual(d["you"]["rank"], 2)
        self.assertTrue(all(set(e) == {"rank", "name", "xp", "avatar", "level", "is_me", "frame", "title"} for e in d["entries"]))

    def test_a_student_can_hide_herself(self):
        self.enable()
        c = self.client_for(self.amina)
        self.assertEqual(c.patch("/api/gamification/profile/", {"hide_from_leaderboard": True}, format="json").status_code, 200)
        d = self.client_for(self.cls_a_mate).get("/api/gamification/leaderboard/").json()
        self.assertEqual([e["name"] for e in d["entries"]], ["Neema J."])
        self.assertTrue(c.get("/api/gamification/leaderboard/").json()["you"]["hidden"])

    def test_profile_validation(self):
        c = self.client_for(self.amina)
        self.assertEqual(c.patch("/api/gamification/profile/", {"avatar": "dragon"}, format="json").status_code, 400)
        self.assertEqual(c.patch("/api/gamification/profile/", {"display_name": "x" * 31}, format="json").status_code, 400)
        self.assertEqual(c.patch("/api/gamification/profile/", {"avatar": "lion", "display_name": "Mama A"}, format="json").status_code, 200)


class AdminSettingsAndEngagementTests(AnalyticsBase):
    def test_only_admins_edit_and_values_are_validated(self):
        self.assertEqual(self.client_for(self.teacher).get("/api/gamification/settings/").status_code, 403)
        a = self.client_for(self.admin)
        self.assertEqual(a.patch("/api/gamification/settings/", {"xp_values": {"submit_exam": 60}}, format="json").status_code, 200)
        self.assertEqual(services.config()["xp"]["submit_exam"], 60)
        self.assertEqual(a.patch("/api/gamification/settings/", {"xp_values": {"submit_exam": -5}}, format="json").status_code, 400)
        self.assertEqual(a.patch("/api/gamification/settings/", {"badge_tiers": {"practice_pro": [10, 20, 30]}}, format="json").status_code, 200)
        self.assertEqual(services.config()["tiers"]["practice_pro"], [10, 20, 30])
        self.assertEqual(a.patch("/api/gamification/settings/", {"reset": True}, format="json").status_code, 200)
        self.assertEqual(services.config()["xp"]["submit_exam"], 50)

    def test_teacher_sees_streak_and_practice_activity_for_own_subject_only(self):
        self.make_exam(self.maths, picks={self.amina: ["b", "b"]})
        services.reward_pending_for(self.amina)
        d = self.client_for(self.teacher).get(f"/api/analytics/subjects/{self.maths.pk}/students/{self.amina.pk}/").json()
        self.assertEqual(d["streak"]["current"], 1)
        self.assertEqual(d["practice_activity"]["practice_sessions"], 0)
        self.assertNotIn("xp_events", d)

    def test_school_engagement_for_admin(self):
        self.make_exam(self.maths, picks={self.amina: ["b", "b"]})
        services.reward_pending_for(self.amina)
        e = self.client_for(self.admin).get("/api/analytics/school/").json()["engagement"]
        self.assertEqual((e["students"], e["active_last_7_days"]), (2, 1))
        self.assertGreater(e["total_xp"], 0)


class JourneyTests(AnalyticsBase):
    def test_journey_and_avatar_lock(self):
        c = self.client_for(self.amina)
        j = c.get("/api/gamification/journey/").json()
        self.assertEqual(j["level"]["level"], 1)
        self.assertGreaterEqual(len(j["levels"]), 15)
        self.assertEqual(j["stats"]["badges_earned"], 0)
        self.assertEqual(c.patch("/api/gamification/profile/", {"avatar": "dragon"}, format="json").status_code, 400)
        self.assertEqual(c.patch("/api/gamification/profile/", {"avatar": "owl"}, format="json").status_code, 200)
        self.make_exam(self.maths, picks={self.amina: ["b", "b"]})
        services.reward_pending_for(self.amina)
        j = c.get("/api/gamification/journey/").json()
        self.assertEqual(j["stats"]["exams_completed"], 1)
        self.assertGreaterEqual(len(j["days"]), 1)
        self.assertEqual(self.client_for(self.teacher).get("/api/gamification/journey/").status_code, 403)


class LanguageTests(AnalyticsBase):
    def test_swahili_student_gets_swahili_text(self):
        self.amina.language = "sw"
        self.amina.save()
        exam, att = self.make_exam(self.maths, picks={self.amina: ["b", "b"]})
        d = self.client_for(self.amina).get(f"/api/results/{att[self.amina.pk].pk}/").json()
        self.assertEqual(d["rewards"]["xp"][0]["label"], "Umewasilisha mtihani")
        state = self.client_for(self.amina).get(f"/api/attempts/{att[self.amina.pk].pk}/").json()
        self.assertEqual(state["message"], "Hongera! Mtihani wako umewasilishwa.")
        self.assertEqual(len(state["tips"]), 3)
        from notifications.models import Notification
        self.assertIn("Matokeo tayari", Notification.objects.get(user=self.amina, kind="results_ready").title)

    def test_catalog_is_public(self):
        from rest_framework.test import APIClient
        d = APIClient().get("/api/i18n/sw/").json()
        self.assertEqual(d["levels"]["7"], "Kipanga")
        self.assertEqual(APIClient().get("/api/i18n/xx/").json()["lang"], "en")


class ProfilePhotoTests(AnalyticsBase):
    def png(self, size=(300, 200)):
        import io

        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", size, (200, 30, 90)).save(buf, "PNG")
        return SimpleUploadedFile("me.png", buf.getvalue(), content_type="image/png")

    def test_photo_is_saved_square_replaced_and_removed(self):
        from PIL import Image
        c = self.client_for(self.amina)
        d = c.post("/api/gamification/profile/photo/", {"photo": self.png()}, format="multipart").json()
        self.assertTrue(d["photo"].endswith(".jpg"))
        p = services.get_profile(self.amina)
        self.assertEqual(Image.open(p.photo.path).size, (services.PHOTO_SIZE, services.PHOTO_SIZE))
        first = p.photo.path
        d2 = c.post("/api/gamification/profile/photo/", {"photo": self.png((50, 50))}, format="multipart").json()
        self.assertNotEqual(d["photo"], d2["photo"])
        import os
        self.assertFalse(os.path.exists(first))  # the old file is deleted
        self.assertEqual(c.get("/api/gamification/me/").json()["profile"]["photo"], d2["photo"])
        self.assertEqual(c.delete("/api/gamification/profile/photo/").json()["photo"], "")

    def test_only_pictures_are_accepted(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        c = self.client_for(self.amina)
        bad = SimpleUploadedFile("x.png", b"not a picture", content_type="image/png")
        self.assertEqual(c.post("/api/gamification/profile/photo/", {"photo": bad}, format="multipart").status_code, 400)
        self.assertEqual(c.post("/api/gamification/profile/photo/", {}, format="multipart").status_code, 400)

    def test_classmates_never_get_the_photo(self):
        mate = type(self.amina).objects.create(username="neema2", first_name="Neema", last_name="Juma", role="student", school_class=self.cls_a, index_number="S9")
        services.award_xp(self.amina, "practice", 40, "p1")
        services.award_xp(mate, "practice", 20, "p2")
        s = SchoolSettings.load()
        s.leaderboard_enabled = True
        s.save()
        self.client_for(self.amina).post("/api/gamification/profile/photo/", {"photo": self.png()}, format="multipart")
        d = self.client_for(mate).get("/api/gamification/leaderboard/").json()
        self.assertTrue(d["entries"])
        self.assertFalse(any("photo" in e for e in d["entries"]))

    def test_teachers_cannot_use_it(self):
        self.assertEqual(self.client_for(self.teacher).post("/api/gamification/profile/photo/", {"photo": self.png()}, format="multipart").status_code, 403)


class AdminGamificationTests(AnalyticsBase):
    def setUp(self):
        super().setUp()
        services.award_xp(self.amina, "submit", 300, "t:1")
        services.award_xp(self.zawadi, "submit", 700, "t:2")
        BadgeAward.objects.create(user=self.zawadi, code="first_steps", tier=3)

    def test_only_admins(self):
        for who in (self.teacher, self.amina):
            for url in ("/api/gamification/admin/overview/", "/api/gamification/admin/students/?q=am"):
                self.assertEqual(self.client_for(who).get(url).status_code, 403)

    def test_overview_ranks_and_counts(self):
        d = self.client_for(self.admin).get("/api/gamification/admin/overview/").json()
        self.assertEqual([t["id"] for t in d["top"]][:2], [self.zawadi.pk, self.amina.pk])
        self.assertEqual(d["top"][0]["gold"], 1)
        self.assertEqual(d["tier_totals"]["gold"], 1)
        self.assertEqual(sum(lv["count"] for lv in d["levels"]), d["students"])
        self.assertEqual(len(d["daily_xp"]), 14)
        self.assertNotIn("marks", str(d).lower())

    def test_search_needs_two_letters_and_detail_shows_rank(self):
        a = self.client_for(self.admin)
        self.assertEqual(a.get("/api/gamification/admin/students/?q=a").json()["results"], [])
        hit = a.get(f"/api/gamification/admin/students/?q={self.amina.first_name[:3]}").json()["results"]
        self.assertIn(self.amina.pk, [h["id"] for h in hit])
        d = a.get(f"/api/gamification/admin/students/{self.amina.pk}/").json()
        self.assertEqual((d["xp"], d["rank"]), (300, 2))
        self.assertEqual(len(d["daily_xp"]), 14)


class NewSchoolSettingsTests(AnalyticsBase):
    """Practice length default and the profile-photo switch."""
    png = ProfilePhotoTests.png

    def test_practice_default_count_is_validated_and_served(self):
        a = self.client_for(self.admin)
        self.assertEqual(a.patch("/api/settings/", {"practice_default_count": 15}, format="json").status_code, 200)
        self.assertEqual(self.client_for(self.amina).get("/api/practice/overview/").json()["default_count"], 15)
        for bad in (7, 0, "x", True):
            self.assertEqual(a.patch("/api/settings/", {"practice_default_count": bad}, format="json").status_code, 400, bad)

    def test_photos_can_be_switched_off(self):
        s = SchoolSettings.load()
        s.student_photos_enabled = False
        s.save()
        c = self.client_for(self.amina)
        self.assertEqual(c.post("/api/gamification/profile/photo/", {"photo": self.png()}, format="multipart").status_code, 403)
        self.assertFalse(c.get("/api/gamification/me/").json()["profile"]["photos_enabled"])
