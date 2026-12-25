import copy

from django.conf import settings
from django.db import models

from .grading import DEFAULT_SCALE


def default_scale():
    return copy.deepcopy(DEFAULT_SCALE)


class SchoolSettings(models.Model):
    """Singleton row (pk=1) holding admin-editable settings (ADM-09)."""

    school_name = models.CharField(max_length=200, default="My School")
    short_name = models.CharField(max_length=40, blank=True, default="")  # "Amani": the app is then "Amani Exams". Blank = first word of the name
    contact_email = models.CharField(max_length=120, blank=True, default="")  # shown on the About, Privacy and Terms pages
    contact_phone = models.CharField(max_length=40, blank=True, default="")
    address = models.CharField(max_length=200, blank=True, default="")
    result_delay_minutes = models.PositiveIntegerField(default=5)  # BR-06
    late_entry_minutes = models.PositiveIntegerField(default=10)  # EXM-04
    question_approval_required = models.BooleanField(default=True)  # QB-09
    show_class_position = models.BooleanField(default=False)
    leaderboard_enabled = models.BooleanField(default=False)
    grade_scale = models.JSONField(default=default_scale)
    logo = models.ImageField(upload_to="school/", blank=True)  # ADM-09
    rules_text = models.TextField(blank=True, default="")  # default rules shown before an exam
    default_theme = models.CharField(max_length=20, default="light")
    festive_theme = models.CharField(max_length=10, default="off")  # school-wide: off | christmas | newyear
    default_language = models.CharField(max_length=2, default="en")
    proximity_alert_meters = models.FloatField(default=20)  # anti-cheat: two students closer than this raise an alert
    proximity_lock_enabled = models.BooleanField(default=False)  # anti-cheat: also lock both students' exam screens until an admin unlocks
    leave_lock_enabled = models.BooleanField(default=True)  # anti-cheat: lock a student's exam once she has left the exam screen more than leave_lock_limit times
    practice_default_count = models.PositiveSmallIntegerField(default=10)  # the quiz length a student's practice page starts on (5, 10, 15 or 20)
    # screenshot / screen-recording protection for students (frontend/components/ScreenGuard.tsx): off | exams (only while writing an exam) | all (every screen)
    screen_protection = models.CharField(max_length=6, default="off")
    student_photos_enabled = models.BooleanField(default=True)  # students may add or change their profile photo (existing photos stay)
    # Per-school regional settings (a school in Kenya or Uganda needs no code change)
    timezone = models.CharField(max_length=40, default="Africa/Dar_es_Salaam")  # IANA name; dates and times on every screen follow it
    phone_dial = models.CharField(max_length=4, default="255")  # country calling code used to read parent phone numbers
    level_label = models.CharField(max_length=20, default="Form")  # "Form", "Grade", "Year", "Standard"
    level_max = models.PositiveSmallIntegerField(default=4)  # the highest level number the school has (Form 4, Grade 12 ...)
    leave_lock_limit = models.PositiveSmallIntegerField(default=3)  # how many times she may leave; the next time locks her until an admin unlocks

    CACHE_KEY, CACHE_SECONDS = "school_settings_row", 15

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
        from django.core.cache import cache
        cache.delete(self.CACHE_KEY)  # the next load() reads the new values at once (other workers within CACHE_SECONDS)

    @classmethod
    def load(cls):
        """The settings row. Read on almost every exam request (lock checks, late entry, proximity), so it is kept in the cache
        for a few seconds instead of costing a query each time. The cache key includes the school (schools/cache.py)."""
        from django.core.cache import cache
        if not getattr(settings, "TESTING", False):
            obj = cache.get(cls.CACHE_KEY)
            if obj is not None:
                return obj
        obj, _ = cls.objects.get_or_create(pk=1)
        if not getattr(settings, "TESTING", False):
            cache.set(cls.CACHE_KEY, obj, cls.CACHE_SECONDS)
        return obj


class AuditLog(models.Model):
    """Append-only (ADM-10). Entries cannot be edited or deleted through the ORM."""

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=60)
    target = models.CharField(max_length=200, blank=True)
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionError("Audit log entries cannot be edited.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Audit log entries cannot be deleted.")


def audit(actor, action, target="", **detail):
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "pk", None) else None,
        action=action,
        target=str(target)[:200],
        detail=detail,
    )


class Presence(models.Model):
    """The last time each person's app was open, and on what: one row per person, refreshed by the app's heartbeat (see core/presence.py).
    Only administrators read it (Who is online)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="presence")
    last_seen = models.DateTimeField(db_index=True)
    session_start = models.DateTimeField()  # moves forward when she comes back after 5 minutes or more away
    ip = models.CharField(max_length=45, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)
    browser = models.CharField(max_length=40, blank=True)
    browser_version = models.CharField(max_length=20, blank=True)
    os = models.CharField(max_length=40, blank=True)
    os_version = models.CharField(max_length=30, blank=True)
    device_type = models.CharField(max_length=10, blank=True)  # mobile | tablet | desktop
    device = models.CharField(max_length=60, blank=True)  # "Samsung SM-A315F", "iPhone", ...
    screen = models.CharField(max_length=14, blank=True)
    connection = models.CharField(max_length=10, blank=True)  # 4g, 3g, wifi ...
    language = models.CharField(max_length=12, blank=True)
    standalone = models.BooleanField(default=False)  # opened from the home screen (installed app)
    page = models.CharField(max_length=80, blank=True)


class PageVisit(models.Model):
    """One stay on one screen of the app by a student (see core/pagevisits.py). Written by the app itself, read only by administrators
    (Staff > Page visits). Only the screen's address inside the app is kept: no search text, no answers, nothing she typed."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="page_visits")
    uid = models.CharField(max_length=36)  # made by the app, so a retried upload never counts a visit twice
    path = models.CharField(max_length=120, db_index=True)  # "/results/", "/exam/" (ids are replaced by :id)
    screen = models.CharField(max_length=60, blank=True)  # the name people know it by: "Results"
    entered_at = models.DateTimeField(db_index=True)
    seconds = models.PositiveIntegerField(default=0)  # time the screen was actually visible
    device_type = models.CharField(max_length=10, blank=True)  # mobile | tablet | desktop
    standalone = models.BooleanField(default=False)  # opened from the home screen (installed app)

    class Meta:
        indexes = [models.Index(fields=["user", "-entered_at"], name="pagevisit_user_time_idx")]
        constraints = [models.UniqueConstraint(fields=["user", "uid"], name="pagevisit_unique_uid")]
