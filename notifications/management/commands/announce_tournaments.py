"""Tell every student that tournaments now have no limits. Run once after the release:

    python manage.py announce_tournaments

It posts one announcement per school (the closable pop-up at the top of the student screen, shown for 14 days). Running it again does nothing:
a school that already has this announcement is skipped. Edit TITLE and BODY below to change the wording."""
from django.core.management.base import BaseCommand
from django_tenants.utils import get_public_schema_name, schema_context

from notifications.models import Announcement
from notifications.services import audience_students
from schools.models import School

TITLE = "Tournaments: no limits / Mashindano: hakuna kikomo"
BODY = ("You can now challenge any student as many times as you like, including the same student again and again, and you can have as many "
        "challenges waiting as you want. Every finished tournament now pays XP, with no daily limit. Open Tournaments to start.\n\n"
        "Sasa unaweza kumpa changamoto mwanafunzi yeyote mara nyingi unavyotaka, hata yule yule tena na tena, na kuwa na changamoto nyingi "
        "zinazosubiri. Kila mashindano yanayokwisha sasa yanalipa XP, bila kikomo cha kila siku. Fungua Mashindano uanze.")


class Command(BaseCommand):
    help = "Post the 'tournaments have no limits' announcement to all students, once per school."

    def handle(self, *args, **opts):
        for s in School.objects.exclude(schema_name=get_public_schema_name()).filter(is_active=True).order_by("schema_name"):
            with schema_context(s.schema_name):
                if Announcement.objects.filter(title=TITLE).exists():
                    self.stdout.write(f"{s.schema_name}: already announced, skipped")
                    continue
                n = audience_students(Announcement.ALL, {}).count()
                Announcement.objects.create(title=TITLE, body=BODY, audience=Announcement.ALL, target={}, recipients=n)
                self.stdout.write(self.style.SUCCESS(f"{s.schema_name}: announced to {n} students"))
