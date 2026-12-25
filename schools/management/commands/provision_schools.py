"""Build every approved school that is not built yet (a safety net for an approval whose background job was cut short by a restart).

  python manage.py provision_schools            # run it from a cron job every few minutes, on the PLATFORM (not for_each_school)
  python manage.py provision_schools --retry    # also try the ones that failed
Applications stuck in "provisioning" for more than 15 minutes are put back to "approved" first.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from schools import provision
from schools.models import SchoolApplication


class Command(BaseCommand):
    help = "Finish setting up approved schools."

    def add_arguments(self, p):
        p.add_argument("--retry", action="store_true", help="also repeat the failed ones")

    def handle(self, *args, retry=False, **o):
        old = timezone.now() - timedelta(minutes=15)
        SchoolApplication.objects.filter(status=SchoolApplication.PROVISIONING, decided_at__lt=old).update(status=SchoolApplication.APPROVED)
        if retry:
            SchoolApplication.objects.filter(status=SchoolApplication.FAILED).update(status=SchoolApplication.APPROVED)
        done = 0
        for pk in list(SchoolApplication.objects.filter(status=SchoolApplication.APPROVED).values_list("pk", flat=True)):
            app = provision.provision(pk)
            if app:
                done += 1
                self.stdout.write(f"built {app.school_name} -> {app.approved_domain}")
            else:
                self.stdout.write(self.style.ERROR(f"application {pk} did not finish (see the dashboard)"))
        self.stdout.write(f"{done} school(s) built")
