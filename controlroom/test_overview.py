"""Schools overview for the platform owner.  python manage.py test controlroom.test_overview"""
from contextlib import nullcontext
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from django.utils import timezone

from core.models import AuditLog
from schools.models import School

from . import stats

PLAIN_STATIC = {"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}
U = get_user_model()


class Base(TestCase):
    def setUp(self):
        cache.clear()
        School.auto_create_schema = False  # no real schema in tests: every "school" reads the one test database

    def tearDown(self):
        School.auto_create_schema = True
        connection.set_schema_to_public()
        cache.clear()

    def students(self, f=0, m=0, o=0, unset=0):
        n = 0
        for g, count in (("female", f), ("male", m), ("other", o), ("", unset)):
            for _ in range(count):
                n += 1
                U.objects.create_user(f"s{n}-{g or 'x'}", password="x", role="student", gender=g)

    def collect(self):
        with mock.patch.object(stats, "schema_context", lambda s: nullcontext()):
            return stats.collect(force=True)


class NumbersTests(Base):
    def test_gender_counts_add_up_and_archived_or_graduated_are_left_out(self):
        self.students(f=3, m=2, o=1, unset=4)
        U.objects.create_user("old", password="x", role="student", gender="female", is_archived=True)
        U.objects.create_user("grad", password="x", role="student", gender="male", graduated=True)
        U.objects.create_user("t1", password="x", role="teacher", gender="female")
        School.objects.create(schema_name="kilimo", name="Kilimo")
        d = self.collect()
        r = d["rows"][0]
        self.assertEqual((r["students"], r["female"], r["male"], r["other"], r["unset"]), (10, 3, 2, 1, 4))
        self.assertEqual(r["teachers"], 1)  # a teacher's gender is not a student count
        self.assertEqual(r["pct_female"], 30.0)
        self.assertEqual(d["totals"]["students"], 10)

    def test_totals_sum_over_schools_and_the_status_follows_recent_activity(self):
        self.students(f=1, m=1)
        s1 = School.objects.create(schema_name="aaa", name="Aaa")
        School.objects.create(schema_name="bbb", name="Bbb", is_active=False)
        d = self.collect()
        self.assertEqual(d["totals"]["students"], 4)  # both "schools" read the same test database
        self.assertEqual({r["schema"]: r["status"] for r in d["rows"]}, {"aaa": "never", "bbb": "suspended"})
        stu = U.objects.filter(role="student").first()
        AuditLog.objects.create(actor=stu, action="login")
        d = self.collect()
        self.assertEqual({r["schema"]: r["status"] for r in d["rows"]}, {"aaa": "active", "bbb": "suspended"})
        self.assertEqual(d["counts"]["active"], 1)
        old = timezone.now() - timedelta(days=60)
        AuditLog.objects.filter(actor=stu).update(created_at=old)
        self.assertEqual(self.collect()["rows"][0]["status"], "quiet")
        AuditLog.objects.filter(actor=stu).update(created_at=timezone.now() - timedelta(days=200))
        self.assertEqual(self.collect()["rows"][0]["status"], "inactive")
        self.assertIsNotNone(s1.pk)

    def test_one_broken_school_does_not_stop_the_others(self):
        self.students(f=1)
        School.objects.create(schema_name="good", name="Good")
        School.objects.create(schema_name="broken", name="Broken")

        def ctx(schema):
            if schema == "broken":
                raise RuntimeError("schema does not exist")
            return nullcontext()
        with mock.patch.object(stats, "schema_context", ctx):
            d = stats.collect(force=True)
        by = {r["schema"]: r for r in d["rows"]}
        self.assertEqual(by["broken"]["status"], "error")
        self.assertIn("schema does not exist", by["broken"]["error"])
        self.assertEqual(by["good"]["students"], 1)
        self.assertEqual(d["totals"]["students"], 1)  # the broken school is not counted

    def test_the_result_is_cached_until_refreshed(self):
        self.students(f=1)
        School.objects.create(schema_name="one", name="One")
        self.collect()
        self.students(m=5)
        with mock.patch.object(stats, "schema_context", lambda s: nullcontext()):
            self.assertEqual(stats.collect()["totals"]["students"], 1)  # from the cache
            self.assertEqual(stats.collect(force=True)["totals"]["students"], 6)


@override_settings(CONTROLROOM_OWNERS="owner", STORAGES=PLAIN_STATIC)
class PageTests(Base):
    def setUp(self):
        super().setUp()
        self.owner = U.objects.create_superuser("owner", password="pw-owner-123")
        self.students(f=2, m=1)
        School.objects.create(schema_name="kilimo", name="Kilimo Secondary")

    def get(self, path):
        with mock.patch.object(stats, "schema_context", lambda s: nullcontext()):
            return self.client.get(path)

    def test_only_the_owner_sees_it(self):
        self.assertEqual(self.client.get("/controlroom/overview/").status_code, 302)
        self.client.force_login(U.objects.create_user("teacher", password="x", is_staff=True))
        self.assertEqual(self.client.get("/controlroom/overview/").status_code, 403)

    def test_page_and_csv(self):
        self.client.force_login(self.owner)
        r = self.get("/controlroom/overview/")
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        self.assertIn("Kilimo Secondary", html)
        self.assertIn("students in all schools", html)
        c = self.get("/controlroom/overview/?format=csv")
        self.assertEqual(c.status_code, 200)
        lines = c.content.decode().strip().splitlines()
        self.assertEqual(lines[0].split(",")[:2], ["school", "schema"])
        self.assertTrue(lines[1].startswith("Kilimo Secondary,kilimo"))
        self.assertTrue(lines[-1].startswith("TOTAL"))
