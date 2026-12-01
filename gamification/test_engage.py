"""Daily chest, quests, season, class goal, rival, mastery, stickers.  python manage.py test gamification.test_engage"""
from datetime import date

from django.test import SimpleTestCase

from analytics.tests import AnalyticsBase
from . import engage, services
from .models import ActivityDay, XPEvent


class PureEngageTests(SimpleTestCase):
    def test_chest_roll_is_fixed_for_a_day_and_pays_a_known_amount(self):
        class U:  # noqa
            pk = 7
        d = date(2026, 12, 1)
        a, b = engage.chest_roll(U, d), engage.chest_roll(U, d)
        self.assertEqual(a, b)
        self.assertIn(a[0], {p for _, p, _ in engage.CHEST_ODDS})
        self.assertEqual(sum(w for w, _, _ in engage.CHEST_ODDS), 100)

    def test_quest_pool_has_unique_ids_and_a_seasonal_theme_for_every_month(self):
        ids = [q[0] for q in engage.QUESTS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(engage.SEASONS), set(range(1, 13)))
        self.assertTrue(set(engage.STICKERS))


class EngageTests(AnalyticsBase):
    def test_chest_needs_a_learning_day_and_pays_once(self):
        c = self.client_for(self.amina)
        self.assertEqual(c.post("/api/gamification/chest/open/").status_code, 409)
        ActivityDay.objects.create(user=self.amina, day=services.timezone.localdate(), source="practice")
        before = services.total_xp(self.amina)
        r = c.post("/api/gamification/chest/open/").json()
        self.assertTrue(r["new"])
        self.assertEqual(services.total_xp(self.amina), before + r["points"])
        r2 = c.post("/api/gamification/chest/open/").json()
        self.assertFalse(r2["new"])
        self.assertEqual(services.total_xp(self.amina), before + r["points"])

    def test_home_payload_and_quest_claim_rules(self):
        c = self.client_for(self.amina)
        d = c.get("/api/gamification/engage/").json()
        self.assertEqual(len(d["quests"]["quests"]), 3)
        self.assertIn(d["chest"]["state"], ("locked", "ready"))
        qid = d["quests"]["quests"][0]["id"]
        self.assertEqual(c.post(f"/api/gamification/quests/{qid}/claim/").status_code, 409)
        self.assertEqual(c.post("/api/gamification/quests/nope/claim/").status_code, 404)
        self.assertEqual(c.get("/api/gamification/engage/").json()["season"]["xp"], services.total_xp(self.amina))

    def test_sticker_only_after_a_finished_duel(self):
        self.assertEqual(self.client_for(self.amina).post("/api/tournaments/999/react/", {"sticker": "fire"}, format="json").status_code, 404)


class RecapAndEngagementTests(AnalyticsBase):
    def test_recap_is_about_her_week_only(self):
        c = self.client_for(self.amina)
        r = c.get("/api/gamification/recap/").json()
        self.assertEqual((r["xp"], r["days"], r["quizzes"]), (0, 0, 0))
        self.assertEqual(c.get("/api/gamification/recap/").status_code, 200)
        self.assertEqual(self.client_for(self.teacher).get("/api/gamification/recap/").status_code, 403)

    def test_admin_engagement_counts_and_lists_unearned_badges(self):
        a = self.client_for(self.admin)
        d = a.get("/api/gamification/admin/engagement/").json()
        self.assertEqual(d["students"], 2)
        self.assertEqual(d["funnel"][0]["n"], 0)
        self.assertGreaterEqual(len(d["never_earned"]), 30)
        self.assertEqual(self.client_for(self.teacher).get("/api/gamification/admin/engagement/").status_code, 403)
