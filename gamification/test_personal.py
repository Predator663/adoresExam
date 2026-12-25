"""Personal look: frames and titles unlock with level.  python manage.py test gamification.test_personal"""
from django.test import SimpleTestCase

from gamification.models import FRAMES


class FrameRulesTests(SimpleTestCase):
    def test_everyone_starts_with_plain_and_ring(self):
        self.assertEqual(FRAMES["none"], 1)
        self.assertEqual(FRAMES["ring"], 1)

    def test_better_frames_need_a_higher_level(self):
        self.assertGreater(FRAMES["crown"], FRAMES["sun"])
        self.assertTrue(all(1 <= lv <= 15 for lv in FRAMES.values()))


class CatalogueGrowthTests(SimpleTestCase):
    def test_fifteen_levels_in_order(self):
        from gamification import rules
        lv = rules.DEFAULT_LEVELS
        self.assertEqual([x["level"] for x in lv], list(range(1, len(lv) + 1)))
        self.assertGreaterEqual(len(lv), 15)
        self.assertEqual([x["xp"] for x in lv], sorted(x["xp"] for x in lv))
        self.assertTrue(all(x["name"] and x["name_sw"] for x in lv))

    def test_every_unlock_is_reachable(self):
        from gamification import rules
        from gamification.models import AVATAR_LEVELS, AVATARS
        top = len(rules.DEFAULT_LEVELS)
        self.assertTrue(all(1 <= v <= top for v in AVATAR_LEVELS.values()))
        self.assertTrue(set(AVATAR_LEVELS) <= set(AVATARS))
        self.assertTrue(all(1 <= v <= top for v in FRAMES.values()))
        self.assertGreaterEqual(len(AVATARS), 24)

    def test_every_badge_has_metric_computed(self):
        import inspect
        from gamification import catalog, services
        src = inspect.getsource(services)
        for b in catalog.BADGES:
            self.assertIn(f'"{b["metric"]}"', src, b["code"])
        self.assertGreaterEqual(len(catalog.BADGES), 30)
