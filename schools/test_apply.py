"""School sign-up: the public form, the owner's decision, and building the school.  python manage.py test schools.test_apply"""
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings

from . import provision
from .models import Domain, School, SchoolApplication

GOOD = {"school_name": "Kilimo Secondary School", "short_name": "Kilimo", "contact_name": "Asha Mushi", "email": "Head@Kilimo.test", "phone": "+255 712 345 678",
        "expected_students": 450, "agree": True, "school_type": "Mixed (girls and boys)", "country": "Tanzania", "region": "Moshi"}


class ApplyBase(TestCase):
    def setUp(self):
        cache.clear()
        School.auto_create_schema = False  # no real schema in tests

    def tearDown(self):
        School.auto_create_schema = True
        connection.set_schema_to_public()

    def post(self, path, data, **kw):
        return self.client.post(path, data, content_type="application/json", **kw)

    def apply(self, **over):
        return self.post("/api/platform/apply/", {**GOOD, **over})


class PublicFormTests(ApplyBase):
    def test_an_application_is_saved_and_the_reference_works_with_the_email(self):
        r = self.apply()
        self.assertEqual(r.status_code, 201, r.content)
        ref = r.json()["reference"]
        app = SchoolApplication.objects.get(reference=ref)
        self.assertEqual((app.status, app.email, app.expected_students), ("pending", "head@kilimo.test", 450))
        s = self.post("/api/platform/status/", {"reference": ref.lower(), "email": "HEAD@kilimo.test"})
        self.assertEqual((s.status_code, s.json()["status"]), (200, "pending"))
        self.assertEqual(self.post("/api/platform/status/", {"reference": ref, "email": "someone@else.test"}).status_code, 404)

    def test_it_works_whatever_school_header_the_web_app_sends(self):
        # the platform's web address is not a school: X-School must not make it fail with unknown_school
        self.assertEqual(self.apply(**{"school_name": "Header School", "email": "h@h.test"}).status_code, 201)
        r = self.post("/api/platform/apply/", {**GOOD, "school_name": "Header Two", "email": "h2@h.test"}, HTTP_X_SCHOOL="platform.example.com")
        self.assertEqual(r.status_code, 201, r.content)

    def test_bad_input_is_refused_with_the_field_named(self):
        from django.core.cache import cache
        for over, field in (({"school_name": ""}, "school_name"), ({"email": "nope"}, "email"), ({"phone": "12"}, "phone"), ({"agree": False}, "agree"),
                            ({"expected_students": "many"}, "expected_students"), ({"requested_domain": "no spaces here"}, "requested_domain")):
            cache.clear()  # the form is rate limited; this test is about the validation
            r = self.apply(**over)
            self.assertEqual((r.status_code, r.json().get("field")), (400, field), over)
        self.assertEqual(SchoolApplication.objects.count(), 0)

    def test_one_open_application_per_email_and_per_name(self):
        self.assertEqual(self.apply().status_code, 201)
        self.assertEqual(self.apply().status_code, 409)
        self.assertEqual(self.apply(email="other@kilimo.test").status_code, 409)  # same school name

    def test_robot_field_and_rate_limit(self):
        r = self.apply(website="http://spam.test")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(SchoolApplication.objects.count(), 0)  # pretended, nothing saved
        for i in range(5):
            self.apply(school_name=f"School number {i}", email=f"s{i}@x.test")
        self.assertEqual(self.apply(school_name="One too many", email="late@x.test").status_code, 429)

    def test_an_address_already_used_is_refused(self):
        s = School(schema_name="taken_a", name="T")
        s.save()
        Domain.objects.create(domain="exams.taken.test", tenant=s)
        self.assertEqual(self.apply(requested_domain="exams.taken.test").status_code, 400)

    def test_answering_a_question_puts_it_back_in_the_queue(self):
        ref = self.apply().json()["reference"]
        SchoolApplication.objects.filter(reference=ref).update(status="info_needed", decision_note="How many classes?")
        r = self.post("/api/platform/reply/", {"reference": ref, "email": "head@kilimo.test", "reply": "Eight classes."})
        self.assertEqual((r.status_code, r.json()["status"]), (200, "pending"))
        self.assertEqual(SchoolApplication.objects.get(reference=ref).reply, "Eight classes.")
        self.assertEqual(self.post("/api/platform/reply/", {"reference": ref, "email": "head@kilimo.test", "reply": "again"}).status_code, 409)


@override_settings(SCHOOL_BASE_DOMAIN="exams.example.com")
class ProvisionTests(ApplyBase):
    def make(self, **kw):
        return SchoolApplication.objects.create(reference="ABCD2345", school_name="Kilimo Secondary School", short_name="Kilimo", contact_name="Asha", email="head@kilimo.test", **kw)

    def test_suggestions_come_from_the_name_and_base_domain(self):
        a = self.make()
        self.assertEqual(provision.suggest_schema(a), "kilimo")
        self.assertEqual(provision.suggest_domain(a), "kilimo.exams.example.com")
        a.requested_domain = "exams.kilimo.ac.tz"
        self.assertEqual(provision.suggest_domain(a), "exams.kilimo.ac.tz")
        School(schema_name="kilimo", name="x").save()
        self.assertEqual(provision.suggest_schema(a), "kilimo_2")

    def test_problems_with_an_address_or_schema_name_are_caught(self):
        s = School(schema_name="used", name="U")
        s.save()
        Domain.objects.create(domain="used.test", tenant=s)
        self.assertTrue(provision.domain_problem("used.test"))
        self.assertTrue(provision.domain_problem("https://x.test"))
        self.assertEqual(provision.domain_problem("fresh.test"), "")
        for bad in ("Public", "public", "1abc", "pg_x", "used", ""):
            self.assertTrue(provision.schema_problem(bad), bad)
        self.assertEqual(provision.schema_problem("fresh_one"), "")

    def test_building_a_school_registers_it_and_emails_the_first_login_once(self):
        a = self.make(status="approved", approved_domain="kilimo.exams.example.com", approved_schema="kilimo")
        with mock.patch.object(provision, "_populate") as pop:
            done = provision.provision(a.pk)
        self.assertEqual(done.status, "active")
        self.assertTrue(Domain.objects.filter(domain="kilimo.exams.example.com", tenant__schema_name="kilimo").exists())
        pop.assert_called_once()
        a.refresh_from_db()
        self.assertEqual((a.school.schema_name, a.handoff_password, a.handoff_username), ("kilimo", "", "admin"))  # password erased after the mail
        self.assertIsNotNone(a.emailed_at)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("https://kilimo.exams.example.com/", mail.outbox[0].body)
        self.assertIn("First password:", mail.outbox[0].body)

    def test_only_one_worker_can_build_the_same_school(self):
        a = self.make(status="approved", approved_domain="one.test", approved_schema="one")
        with mock.patch.object(provision, "_populate"):
            self.assertIsNotNone(provision.provision(a.pk))
            self.assertIsNone(provision.provision(a.pk))  # already active: nothing happens twice
        self.assertEqual(School.objects.filter(schema_name="one").count(), 1)

    def test_a_failure_is_kept_for_the_owner_and_a_retry_reuses_the_half_built_school(self):
        a = self.make(status="approved", approved_domain="two.test", approved_schema="two")
        with mock.patch.object(provision, "_populate", side_effect=RuntimeError("disk full")):
            self.assertIsNone(provision.provision(a.pk))
        a.refresh_from_db()
        self.assertEqual(a.status, "failed")
        self.assertIn("disk full", a.error)
        SchoolApplication.objects.filter(pk=a.pk).update(status="approved")
        with mock.patch.object(provision, "_populate"):
            self.assertEqual(provision.provision(a.pk).status, "active")
        self.assertEqual(School.objects.filter(schema_name="two").count(), 1)
        self.assertEqual(Domain.objects.filter(domain="two.test").count(), 1)

    def test_without_email_the_password_stays_for_the_owner_to_hand_over(self):
        a = self.make(status="approved", approved_domain="three.test", approved_schema="three")
        with mock.patch.object(provision, "_populate"), mock.patch.object(provision, "send_mail", side_effect=OSError("no smtp")):
            provision.provision(a.pk)
        a.refresh_from_db()
        self.assertEqual(a.status, "active")
        self.assertEqual(len(a.handoff_password), 12)
        self.assertIsNone(a.emailed_at)


class DashboardTests(ApplyBase):
    def setUp(self):
        super().setUp()
        User = get_user_model()
        self.owner = User.objects.create_superuser("owner", password="pw-owner-123")
        self.app = SchoolApplication.objects.create(reference="WXYZ2345", school_name="Mwanga Secondary", short_name="Mwanga", contact_name="Neema", email="n@mwanga.test")

    def login(self):
        self.client.force_login(self.owner)

    def test_only_the_owner_sees_it(self):
        self.assertEqual(self.client.get("/controlroom/schools/").status_code, 302)  # to the sign-in
        User = get_user_model()
        self.client.force_login(User.objects.create_user("teacher", password="x", is_staff=True))
        self.assertEqual(self.client.get("/controlroom/schools/").status_code, 403)

    def test_list_detail_and_the_waiting_number(self):
        self.login()
        r = self.client.get("/controlroom/schools/")
        self.assertContains(r, "Mwanga Secondary")
        self.assertContains(self.client.get(f"/controlroom/schools/{self.app.pk}/"), "Approve and build the school")

    def test_rejecting_needs_a_reason_and_the_applicant_sees_it(self):
        self.login()
        url = f"/controlroom/schools/{self.app.pk}/decide/"
        self.client.post(url, {"action": "reject", "note": ""})
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "pending")
        self.client.post(url, {"action": "reject", "note": "We could not verify the school."})
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "rejected")
        s = self.post("/api/platform/status/", {"reference": "WXYZ2345", "email": "n@mwanga.test"}).json()
        self.assertEqual((s["status"], s["note"]), ("rejected", "We could not verify the school."))

    def test_approving_checks_the_address_then_starts_the_build(self):
        self.login()
        url = f"/controlroom/schools/{self.app.pk}/decide/"
        self.client.post(url, {"action": "approve", "domain": "https://bad", "schema": "mwanga"})
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "pending")
        with mock.patch.object(provision, "start_in_background") as go:
            self.client.post(url, {"action": "approve", "domain": "mwanga.test", "schema": "mwanga"})
        self.app.refresh_from_db()
        self.assertEqual((self.app.status, self.app.approved_domain, self.app.approved_schema, self.app.decided_by), ("approved", "mwanga.test", "mwanga", "owner"))
        go.assert_called_once_with(self.app.pk)

    def test_the_first_login_is_shown_once_then_erased(self):
        self.login()
        SchoolApplication.objects.filter(pk=self.app.pk).update(status="active", handoff_username="admin", handoff_password="abc123xyz789", approved_domain="mwanga.test")
        r = self.client.post(f"/controlroom/schools/{self.app.pk}/decide/", {"action": "reveal"})
        self.assertContains(r, "abc123xyz789")
        self.assertEqual(SchoolApplication.objects.get(pk=self.app.pk).handoff_password, "")
        r = self.client.post(f"/controlroom/schools/{self.app.pk}/decide/", {"action": "reveal"}, follow=True)
        self.assertNotContains(r, "abc123xyz789")


class RegionDefaults(ApplyBase):
    def test_country_gives_time_zone_and_calling_code(self):
        self.assertEqual(provision.regional_defaults(" Kenya "), ("Africa/Nairobi", "254"))
        self.assertEqual(provision.regional_defaults("SOUTH  AFRICA"), ("Africa/Johannesburg", "27"))
        self.assertIsNone(provision.regional_defaults("Atlantis"))
        self.assertIsNone(provision.regional_defaults(""))
