from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models

from .hashers import FastPasswordHasher


ACCENTS = {"teal", "ocean", "plum", "rose", "amber", "slate"}  # a student's own colour on top of her theme
def school_language():
    """A new account starts in the school's default language (Settings)."""
    from django.db import DatabaseError, transaction

    from core.models import SchoolSettings
    try:
        with transaction.atomic():
            return SchoolSettings.load().default_language
    except DatabaseError:  # no settings table here (platform schema, first migrate)
        return "en"


THEMES = {"light", "dark", "high_contrast", "colour_blind", "soft", "mw3"}  # ACC-01


class AmaniUserManager(UserManager):
    """`manage.py createsuperuser` must make a real Super Admin. Without this the account gets the default
    role (student) and the web app treats it as a student even though it can open /django-admin/."""

    def create_superuser(self, username, email=None, password=None, **extra):
        extra.setdefault("role", "super_admin")
        return super().create_superuser(username, email, password, **extra)


class User(AbstractUser):
    objects = AmaniUserManager()

    class Role(models.TextChoices):
        STUDENT = "student"
        TEACHER = "teacher"
        ADMIN = "admin"
        SUPER_ADMIN = "super_admin"

    role = models.CharField(max_length=12, choices=Role.choices, default=Role.STUDENT)
    index_number = models.CharField(max_length=40, blank=True, db_index=True)
    school_class = models.ForeignKey(
        "academics.SchoolClass", null=True, blank=True, on_delete=models.SET_NULL, related_name="students"
    )
    must_change_password = models.BooleanField(default=False)
    temp_serial = models.PositiveIntegerField(default=0)  # counts the starting passwords issued to her (see accounts/temp_password.py)
    temp_issued_at = models.DateTimeField(null=True, blank=True)  # when the current starting password was issued; empty = not issued that way
    is_archived = models.BooleanField(default=False)  # ADM-01: delete = archive, restorable
    failed_logins = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    language = models.CharField(max_length=2, default=school_language)
    theme = models.CharField(max_length=20, blank=True, default="")  # "" = she has not chosen: follow the school's default theme (Settings)
    accent = models.CharField(max_length=12, blank=True, default="")  # "" = the school's own green
    # Optional. Used only for the school's own lists and the platform statistics; never for permissions or exam rules.
    GENDERS = [("female", "Female"), ("male", "Male"), ("other", "Other")]
    gender = models.CharField(max_length=6, blank=True, default="", choices=GENDERS)
    graduated = models.BooleanField(default=False)  # ADM-01
    # Accessibility preferences (ACC-02, ACC-03, ACC-06); the app reads these and applies them.
    text_size = models.PositiveSmallIntegerField(default=100)  # percent, 100-200
    line_spacing = models.FloatField(default=1.5)
    dyslexia_font = models.BooleanField(default=False)
    reduce_motion = models.BooleanField(default=False)
    read_aloud = models.BooleanField(default=False)

    # Students use the fast hasher so hundreds can log in at once; everybody else keeps the strong one.
    def set_password(self, raw_password):
        if self.role == self.Role.STUDENT and raw_password is not None:
            self.password = make_password(raw_password, hasher=FastPasswordHasher.algorithm)
            self._password = raw_password
        else:
            super().set_password(raw_password)

    def check_password(self, raw_password):
        if self.role == self.Role.STUDENT and (self.password or "").startswith(FastPasswordHasher.algorithm + "$"):
            return check_password(raw_password, self.password)  # no setter: no re-hash and no database write on every login
        return super().check_password(raw_password)  # an old PBKDF2 student hash is verified once, then replaced by the fast one

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_teacher(self):
        return self.role == self.Role.TEACHER

    @property
    def is_admin_role(self):
        return self.role in (self.Role.ADMIN, self.Role.SUPER_ADMIN)

    @property
    def is_staff_role(self):
        return self.role != self.Role.STUDENT


class BulkUploadBatch(models.Model):
    PENDING, CONFIRMED = "pending", "confirmed"
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    rows = models.JSONField(default=list)  # validated rows waiting for confirmation
    report = models.JSONField(default=dict)
    status = models.CharField(max_length=10, default=PENDING)
    created_user_ids = models.JSONField(default=list)
