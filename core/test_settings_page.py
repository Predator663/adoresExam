"""Every option on Staff > Settings must save and read back; the language default must reach new accounts."""
from django.test import TestCase

from accounts.models import User

from .models import SchoolSettings

CHANGES = {"school_name": "Test School", "short_name": "TS", "contact_email": "a@b.tz", "contact_phone": "0700", "address": "Arusha",
           "rules_text": "Be quiet", "default_theme": "dark", "default_language": "sw", "festive_theme": "newyear", "timezone": "Africa/Nairobi",
           "phone_dial": "254", "level_label": "Grade", "level_max": 12, "result_delay_minutes": 5, "late_entry_minutes": 7,
           "show_class_position": False, "proximity_alert_meters": 30.0, "proximity_lock_enabled": True, "leave_lock_enabled": False,
           "leave_lock_limit": 5, "screen_protection": "all", "leaderboard_enabled": False, "practice_default_count": 15, "student_photos_enabled": False}


class SettingsPageTests(TestCase):
    def test_every_option_saves(self):
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(User.objects.create(username="boss", role="super_admin"))
        r = client.patch("/api/settings/", CHANGES, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        got = client.get("/api/settings/").json()
        self.assertEqual({k: got[k] for k in CHANGES}, CHANGES)

    def test_automatic_holiday_dates(self):
        from datetime import datetime, timezone as tz
        from unittest import mock

        from .views import festive_now
        s = SchoolSettings(festive_theme="auto", timezone="Africa/Dar_es_Salaam")
        for month, day, hour, want in [(11, 30, 12, "off"), (12, 1, 12, "christmas"), (12, 30, 12, "christmas"), (12, 30, 22, "newyear"), (1, 7, 12, "newyear"), (1, 8, 12, "off")]:
            with mock.patch("django.utils.timezone.now", return_value=datetime(2027, month, day, hour, tzinfo=tz.utc)):
                self.assertEqual(festive_now(s), want, (month, day, hour))

    def test_new_account_uses_school_language(self):
        s = SchoolSettings.load()
        s.default_language = "sw"
        s.save()
        self.assertEqual(User.objects.create(username="new").language, "sw")

    def test_default_theme_reaches_only_people_without_their_own(self):
        from accounts.views import user_payload
        s = SchoolSettings.load()
        s.default_theme = "soft"
        s.save()
        self.assertEqual(user_payload(User.objects.create(username="a"))["theme"], "soft")
        self.assertEqual(user_payload(User.objects.create(username="b", theme="dark"))["theme"], "dark")
