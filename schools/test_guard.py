"""School-data commands refuse to run on the platform schema.  python manage.py test schools.test_guard"""
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase, override_settings

from .guard import require_school


class Guard(TestCase):
    def tearDown(self):
        connection.set_schema_to_public()

    @override_settings(TESTING=False)
    def test_on_the_platform_it_says_how_to_run_it_for_schools(self):
        connection.set_schema_to_public()
        with self.assertRaises(CommandError) as c:
            require_school("purge_locations")
        self.assertIn("for_each_school purge_locations", str(c.exception))

    @override_settings(TESTING=False)
    def test_the_commands_are_guarded(self):
        connection.set_schema_to_public()
        for name in ("purge_locations", "calibrate_difficulty", "seed_question_bank", "rotate_initial_passwords", "exam_selftest"):
            with self.assertRaises(CommandError, msg=name):
                call_command(name)

    def test_inside_the_test_database_it_stays_out_of_the_way(self):
        require_school("purge_locations")  # no error
