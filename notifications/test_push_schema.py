"""Push notifications and the scheduler must stay inside the right school.  python manage.py test notifications.test_push_schema"""
from contextlib import contextmanager
from unittest import mock

from django.core.management import call_command
from django.db import connection
from django.test import TestCase

from notifications import push


class PushSchool(TestCase):
    def test_the_background_thread_is_told_the_school(self):
        with mock.patch.object(push, "configured", return_value=True), mock.patch.object(push.threading, "Thread") as T:
            connection.set_schema_to_public()
            push.send_push([1], "t")
            self.assertEqual(T.call_args.kwargs["args"][-1], connection.schema_name)

    def test_worker_works_inside_that_school(self):
        seen = []

        @contextmanager
        def ctx(schema):
            seen.append(schema)
            yield
        with mock.patch("django_tenants.utils.schema_context", ctx), mock.patch.object(push, "_send_all") as s:
            push._worker([1], "t", "b", "/", "kilimo")
        self.assertEqual(seen, ["kilimo"])
        s.assert_called_once()


class SchedulerAllSchools(TestCase):
    def test_from_the_platform_it_visits_every_active_school(self):
        from schools.models import School
        from exams.management.commands import run_scheduler as rs
        School.auto_create_schema = False
        try:
            School.objects.create(schema_name="aaa", name="A")
            School.objects.create(schema_name="bbb", name="B", is_active=False)
            seen = []

            @contextmanager
            def ctx(schema):
                seen.append(schema)
                yield
            with mock.patch.object(rs, "schema_context", ctx), mock.patch.object(rs.Command, "_one_school"):
                call_command("run_scheduler")
            self.assertEqual(seen, ["aaa"])  # the suspended school is skipped
        finally:
            School.auto_create_schema = True
