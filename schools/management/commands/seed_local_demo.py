"""Three sample schools with students for testing on YOUR OWN computer (never on a real server).

    python manage.py seed_local_demo

kilimo.localhost  Form 1-4, Tanzania, mixed genders, students have signed in recently  -> shows as ACTIVE
bahari.localhost  Grade 7-12, Kenya time zone and phone code, gender incl. "other"      -> shows as NEVER USED
mlima.localhost   a small school that is switched off                                    -> shows as SUSPENDED
Every login is printed at the end. Safe to run again: schools that exist are left alone.
"""
import random

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django_tenants.utils import schema_context

from schools.models import School

FIRST_F = ["Amina", "Neema", "Zawadi", "Upendo", "Rehema", "Fatuma", "Asha", "Grace", "Mwajuma", "Happy", "Latifa", "Joyce", "Salma", "Esther", "Tumaini", "Witness"]
FIRST_M = ["Juma", "Baraka", "Hamisi", "Daudi", "Emmanuel", "Said", "Peter", "Rashidi", "Elias", "Kelvin", "Omari", "Michael", "Yusuf", "Isaya", "Frank", "Gift"]
LAST = ["Mushi", "Kimaro", "Mwakyusa", "Ndege", "Salum", "Massawe", "Komba", "Lyimo", "Mrema", "Mtui", "Kileo", "Chuwa", "Nyerere", "Msuya", "Makame", "Shayo"]

SCHOOLS = [
    # name, schema, domain, class names (level, stream), students, gender mix (female, male, other, unset), settings, active_logins, suspended
    dict(name="Kilimo Secondary School", schema="kilimo", domain="kilimo.localhost", short="Kilimo", prefix="KIL",
         classes=[("Form 1", 1, "A"), ("Form 2", 2, "A"), ("Form 3", 3, "A"), ("Form 4", 4, "A")], n=48, mix=(26, 18, 0, 4), regional={}, logins=True, off=False),
    dict(name="Bahari Academy", schema="bahari", domain="bahari.localhost", short="Bahari", prefix="BAH",
         classes=[("Grade 7", 7, ""), ("Grade 8", 8, ""), ("Grade 9", 9, ""), ("Grade 10", 10, "")], n=36, mix=(15, 17, 2, 2),
         regional=dict(timezone="Africa/Nairobi", phone_dial="254", level_label="Grade", level_max=12), logins=False, off=False),
    dict(name="Mlima Girls School", schema="mlima", domain="mlima.localhost", short="Mlima", prefix="MLI",
         classes=[("Form 1", 1, "")], n=10, mix=(10, 0, 0, 0), regional={}, logins=False, off=True),
]


class Command(BaseCommand):
    help = "Create three sample schools with students, for testing locally."

    def handle(self, *args, **o):
        if not settings.DEBUG:
            raise CommandError("seed_local_demo is for your own computer only (it needs DJANGO_DEBUG=1). Refusing to run.")
        rnd = random.Random(7)
        User = get_user_model()
        logins = []
        for s in SCHOOLS:
            if School.objects.filter(schema_name=s["schema"]).exists():
                self.stdout.write(f"{s['schema']}: already there, left alone")
                continue
            call_command("create_school", s["name"], domain=[s["domain"]], schema=s["schema"], short_name=s["short"],
                         admin_username="admin", admin_password="Admin#12345", owner_username="owner", owner_password="Owner#12345",
                         email=f"office@{s['domain']}", phone="0712345678", address="Local test", stdout=self.stdout)
            with schema_context(s["schema"]):
                from academics.models import SchoolClass
                from core.models import AuditLog, SchoolSettings
                if s["regional"]:
                    st = SchoolSettings.load()
                    for k, v in s["regional"].items():
                        setattr(st, k, v)
                    st.save()
                User.objects.filter(username__in=["admin", "owner"]).update(must_change_password=False)
                User.objects.create_user("teacher1", password="Teach#12345", role="teacher", first_name="Test", last_name="Teacher")
                cls = [SchoolClass.objects.create(name=n, form_level=lv, stream=stream) for n, lv, stream in s["classes"]]
                genders = ["female"] * s["mix"][0] + ["male"] * s["mix"][1] + ["other"] * s["mix"][2] + [""] * s["mix"][3]
                rnd.shuffle(genders)
                made = []
                for i, g in enumerate(genders[: s["n"]]):
                    first = rnd.choice(FIRST_M if g == "male" else FIRST_F if g == "female" else FIRST_F + FIRST_M)
                    idx = f"{s['prefix']}{i + 1:03d}"
                    u = User.objects.create_user(f"{first.lower()}{i + 1}", password=idx, role="student", first_name=first, last_name=rnd.choice(LAST),
                                                 index_number=idx, school_class=cls[i % len(cls)], gender=g, must_change_password=False)
                    made.append(u)
                if s["logins"]:
                    for u in made[: len(made) * 3 // 4]:  # three quarters of the students have signed in lately
                        AuditLog.objects.create(actor=u, action="login")
                first_student = made[0]
                logins.append((s["domain"], "admin", "Admin#12345", "school administrator"))
                logins.append((s["domain"], "teacher1", "Teach#12345", "teacher"))
                logins.append((s["domain"], first_student.username, first_student.index_number, f"student ({first_student.first_name}; every student's password is the index number)"))
            if s["off"]:
                School.objects.filter(schema_name=s["schema"]).update(is_active=False)
        self.stdout.write(self.style.SUCCESS("\nDemo schools are ready. Logins:"))
        for dom, u, p, what in logins:
            self.stdout.write(f"  http://{dom}:3000/login/   {u} / {p}   ({what})")
        self.stdout.write("  Platform (owner): http://localhost:8000/controlroom/overview/   owner / Owner#12345  (made by setup.bat)")
