from django.db import models
from django_tenants.models import DomainMixin, TenantMixin


class School(TenantMixin):
    """One school = one PostgreSQL schema inside the same database. Its users, classes, exams, results ... live only there."""

    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True, help_text="Untick to suspend the school: its web app and API answer 'suspended'. Nothing is deleted.")
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    auto_create_schema = True   # the schema (and its tables) is created when the row is saved
    auto_drop_schema = False    # NEVER drop a school's data because a row was deleted

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name or self.schema_name


class Domain(DomainMixin):
    """A web address that belongs to a school: the address of its web app (what the browser sends as X-School), e.g. exams.school.ac.tz."""


class SchoolApplication(models.Model):
    """A school asking to join (the public sign-up form). It lives in the PLATFORM schema. The platform owner approves or rejects it in
    Control room > School applications; approving builds the school (schools/provision.py)."""

    PENDING, INFO, APPROVED, PROVISIONING, ACTIVE, REJECTED, FAILED = "pending", "info_needed", "approved", "provisioning", "active", "rejected", "failed"
    STATUS = [(PENDING, "Waiting for approval"), (INFO, "More information needed"), (APPROVED, "Approved, being set up"), (PROVISIONING, "Being set up"),
              (ACTIVE, "Active"), (REJECTED, "Rejected"), (FAILED, "Set-up failed")]

    reference = models.CharField(max_length=12, unique=True)  # what the applicant keeps (with their e-mail) to check progress
    status = models.CharField(max_length=14, choices=STATUS, default=PENDING, db_index=True)
    school_name = models.CharField(max_length=200)
    short_name = models.CharField(max_length=40, blank=True, default="")
    school_type = models.CharField(max_length=60, blank=True, default="")  # girls / boys / mixed / primary / secondary ... free text
    country = models.CharField(max_length=60, blank=True, default="")
    region = models.CharField(max_length=80, blank=True, default="")
    address = models.CharField(max_length=200, blank=True, default="")
    contact_name = models.CharField(max_length=120)
    contact_role = models.CharField(max_length=80, blank=True, default="")
    email = models.CharField(max_length=120, db_index=True)
    phone = models.CharField(max_length=40, blank=True, default="")
    expected_students = models.PositiveIntegerField(default=0)
    levels = models.CharField(max_length=200, blank=True, default="")
    requested_domain = models.CharField(max_length=253, blank=True, default="")
    message = models.TextField(blank=True, default="")
    reply = models.TextField(blank=True, default="")  # the applicant's answer when more information was asked for
    # the platform owner's side
    decision_note = models.TextField(blank=True, default="")  # shown to the applicant (reason, or the question)
    approved_domain = models.CharField(max_length=253, blank=True, default="")
    approved_schema = models.CharField(max_length=63, blank=True, default="")
    error = models.TextField(blank=True, default="")
    school = models.OneToOneField(School, null=True, blank=True, on_delete=models.SET_NULL, related_name="application")
    handoff_username = models.CharField(max_length=60, blank=True, default="")
    handoff_password = models.CharField(max_length=60, blank=True, default="")  # kept only until it was e-mailed or the owner has read it once; then erased
    emailed_at = models.DateTimeField(null=True, blank=True)
    submitted_ip = models.CharField(max_length=45, blank=True, default="")
    submitted_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.CharField(max_length=80, blank=True, default="")

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.school_name} ({self.get_status_display()})"
