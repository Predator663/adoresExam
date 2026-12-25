"""Two REAL schools in a PostgreSQL database: nothing one school does is visible to the other.
Slow (it builds two schemas), so it only runs when asked:

    RUN_TENANT_TESTS=1 python manage.py test schools.test_isolation

Needs PostgreSQL and a database user that may create schemas (the normal one does)."""
import os
import unittest

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TransactionTestCase
from django_tenants.utils import schema_context

from .models import Domain, School

PG = connection.vendor == "postgresql" and os.environ.get("RUN_TENANT_TESTS") == "1"


@unittest.skipUnless(PG, "set RUN_TENANT_TESTS=1 and use PostgreSQL")
class TwoSchools(TransactionTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        School.auto_create_schema = True
        connection.set_schema_to_public()
        cls.a = School.objects.create(schema_name="iso_a", name="Iso A")
        cls.b = School.objects.create(schema_name="iso_b", name="Iso B")
        Domain.objects.create(domain="a.iso.test", tenant=cls.a, is_primary=True)
        Domain.objects.create(domain="b.iso.test", tenant=cls.b, is_primary=True)

    @classmethod
    def tearDownClass(cls):
        connection.set_schema_to_public()
        for s in (cls.a, cls.b):
            s.auto_drop_schema = True
            s.delete(force_drop=True)
        super().tearDownClass()

    def setUp(self):
        connection.set_schema_to_public()

    def test_rows_stay_in_their_school(self):
        from core.models import SchoolSettings
        U = get_user_model()
        with schema_context("iso_a"):
            U.objects.create_user("ann", password="Pw12345!xyz", role="student", gender="female")
            s = SchoolSettings.load(); s.school_name = "School A"; s.timezone = "Africa/Lagos"; s.save()
        with schema_context("iso_b"):
            self.assertFalse(U.objects.filter(username="ann").exists())
            self.assertEqual(U.objects.count(), 0)
            self.assertEqual(SchoolSettings.load().school_name, "My School")
            self.assertEqual(SchoolSettings.load().timezone, "Africa/Dar_es_Salaam")
        with schema_context("iso_a"):
            self.assertEqual(U.objects.count(), 1)

    def test_the_same_username_can_exist_in_both_schools(self):
        U = get_user_model()
        for sc in ("iso_a", "iso_b"):
            with schema_context(sc):
                U.objects.create_user("twin", password="Pw12345!xyz", role="student")
        for sc in ("iso_a", "iso_b"):
            with schema_context(sc):
                self.assertEqual(U.objects.filter(username="twin").count(), 1)

    def test_a_login_works_only_in_its_own_school(self):
        U = get_user_model()
        with schema_context("iso_a"):
            U.objects.create_user("only_a", password="Pw12345!xyz", role="student")
        body = {"username": "only_a", "password": "Pw12345!xyz"}
        ok = self.client.post("/api/auth/login/", body, content_type="application/json", HTTP_X_SCHOOL="a.iso.test")
        self.assertEqual(ok.status_code, 200, ok.content)
        no = self.client.post("/api/auth/login/", body, content_type="application/json", HTTP_X_SCHOOL="b.iso.test")
        self.assertIn(no.status_code, (400, 401))
        token = ok.json().get("token")
        if token:  # school A's token is worthless in school B
            r = self.client.get("/api/me/", HTTP_AUTHORIZATION=f"Token {token}", HTTP_X_SCHOOL="b.iso.test")
            self.assertEqual(r.status_code, 401)

    def test_branding_and_unknown_or_suspended_addresses(self):
        with schema_context("iso_a"):
            from core.models import SchoolSettings
            s = SchoolSettings.load(); s.school_name = "School A"; s.save()
        self.assertEqual(self.client.get("/api/branding/", HTTP_X_SCHOOL="a.iso.test").json()["school_name"], "School A")
        self.assertEqual(self.client.get("/api/branding/", HTTP_X_SCHOOL="b.iso.test").json()["school_name"], "My School")
        r = self.client.get("/api/branding/", HTTP_X_SCHOOL="nowhere.iso.test")
        self.assertEqual((r.status_code, r.json()["code"]), (404, "unknown_school"))
        School.objects.filter(pk=self.b.pk).update(is_active=False)
        try:
            from schools import middleware
            middleware._DOMAIN_CACHE.clear()
            r = self.client.get("/api/branding/", HTTP_X_SCHOOL="b.iso.test")
            self.assertEqual((r.status_code, r.json()["code"]), (403, "school_suspended"))
        finally:
            School.objects.filter(pk=self.b.pk).update(is_active=True)
            middleware._DOMAIN_CACHE.clear()

    def test_the_overview_counts_each_school_on_its_own(self):
        from controlroom import stats
        U = get_user_model()
        with schema_context("iso_a"):
            for i, g in enumerate(("female", "female", "male")):
                U.objects.create_user(f"a{i}", password="x", role="student", gender=g)
        with schema_context("iso_b"):
            U.objects.create_user("b0", password="x", role="student")
        d = stats.collect(force=True)
        by = {r["schema"]: r for r in d["rows"]}
        self.assertEqual((by["iso_a"]["students"], by["iso_a"]["female"], by["iso_a"]["male"]), (3, 2, 1))
        self.assertEqual((by["iso_b"]["students"], by["iso_b"]["unset"]), (1, 1))
