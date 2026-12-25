"""Commands that read or change a school's data must run INSIDE a school. On the platform schema those tables do not exist, so without this
guard they stop with a confusing database error."""
from django.conf import settings
from django.core.management.base import CommandError
from django.db import connection
from django_tenants.utils import get_public_schema_name


def require_school(command_name):
    if getattr(settings, "TESTING", False):
        return
    if connection.schema_name == get_public_schema_name():
        raise CommandError(f"{command_name} works inside a school. Run it for every school:\n    python manage.py for_each_school {command_name}\n"
                           f"or for one:  python manage.py for_each_school --only <schema> {command_name}")
