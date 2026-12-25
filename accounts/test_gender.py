"""Gender (optional), class level names and phone numbers for schools in other countries.  python manage.py test accounts.test_gender"""
from unittest import mock

from django.test import SimpleTestCase, TestCase

from guardians.phones import mask, normalize_phone

from . import services


class GenderWords(SimpleTestCase):
    def test_common_spellings(self):
        for raw, want in (("F", "female"), ("female", "female"), ("Girl", "female"), ("Kike", "female"), ("M", "male"), (" MALE ", "male"), ("boy", "male"),
                          ("kiume", "male"), ("Other", "other"), ("", ""), (None, "")):
            self.assertEqual(services.normalize_gender(raw), want, raw)
        self.assertIsNone(services.normalize_gender("banana"))


class Levels(SimpleTestCase):
    def test_form_default_and_grade_school(self):
        with mock.patch.object(services, "level_settings", return_value=("Form", 4)):
            self.assertEqual(services._form_level("Form 2"), 2)
            self.assertEqual(services._form_level("Pre-Form One"), 0)
            self.assertIsNone(services._form_level("Grade 10"))  # beyond this school's highest level
            self.assertEqual(services._class_name("3", False), "Form 3")
        with mock.patch.object(services, "level_settings", return_value=("Grade", 12)):
            self.assertEqual(services._form_level("Grade 10 B"), 10)
            self.assertEqual(services._class_name("10", False), "Grade 10")
            self.assertEqual(services._class_name("13", False), "13")  # not a level: left as typed


class Phones(SimpleTestCase):
    def test_tanzania_is_unchanged(self):
        for raw in ("0712 345 678", "712345678", "255712345678", "+255 712 345 678", 712345678.0):
            self.assertEqual(normalize_phone(raw, "255"), "+255712345678", raw)
        self.assertIsNone(normalize_phone("0512345678", "255"))
        self.assertEqual(mask("+255712345678"), "+255 7•• ••• 678")

    def test_kenya_and_international(self):
        self.assertEqual(normalize_phone("0712 345 678", "254"), "+254712345678")
        self.assertEqual(normalize_phone("254712345678", "254"), "+254712345678")
        self.assertEqual(normalize_phone("+254 712 345 678", "254"), "+254712345678")
        self.assertEqual(normalize_phone("+44 7911 123456", "254"), "+447911123456")  # another country: kept as written
        self.assertIsNone(normalize_phone("12", "254"))
        self.assertEqual(mask("+254712345678"), "+254 ••• 678")


class Settings(SimpleTestCase):
    def test_regional_settings_are_checked(self):
        from core.views import clean_settings
        ok, err = clean_settings({"timezone": "Africa/Nairobi", "phone_dial": "+254", "level_label": " Grade ", "level_max": "12"})
        self.assertEqual((ok, err), ({"timezone": "Africa/Nairobi", "phone_dial": "254", "level_label": "Grade", "level_max": 12}, {}))
        ok, err = clean_settings({"timezone": "Mars/Base", "phone_dial": "abc", "level_label": "", "level_max": "40"})
        self.assertEqual(sorted(err), ["level_label", "level_max", "phone_dial", "timezone"])
        self.assertEqual(ok, {})


class SettingsAndStudents(TestCase):
    def test_branding_exposes_the_regional_settings_and_the_default_name_is_neutral(self):
        d = self.client.get("/api/branding/").json()
        self.assertEqual((d["timezone"], d["phone_dial"], d["level_label"], d["level_max"]), ("Africa/Dar_es_Salaam", "255", "Form", 4))
        self.assertNotIn("Girls", d["school_name"])

    def test_time_zone_follows_the_school(self):
        from django.utils import timezone
        from core.models import SchoolSettings
        s = SchoolSettings.load()
        s.timezone = "Africa/Lagos"
        s.save()
        self.client.get("/api/branding/")
        # the middleware resets the zone after each request, so nothing leaks into the next one
        self.assertEqual(str(timezone.get_current_timezone()), "Africa/Dar_es_Salaam")
