"""Turn an approved SchoolApplication into a working school: its own data area (schema), its web address, the school administrator.

Building a school's tables takes about a minute, longer than a web request may, so approving only marks the application "approved" and
starts this in the background (a thread). `manage.py provision_schools` (run it from a cron job) picks up anything a restart interrupted.
Safe to repeat: one worker claims the application (approved -> provisioning) in a single UPDATE, and a half-built school is reused.
"""
import logging
import re
import threading

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import close_old_connections
from django.utils import timezone
from django.utils.crypto import get_random_string
from django_tenants.utils import get_public_schema_name, schema_context

from .branding import set_identity
from .middleware import SCHEMA_RE, clean_host
from .models import Domain, School, SchoolApplication

log = logging.getLogger(__name__)
ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def base_domain():
    """SCHOOL_BASE_DOMAIN='exams.example.com': every school may then get <name>.exams.example.com (needs a wildcard DNS record + wildcard domain on the web host)."""
    return clean_host(getattr(settings, "SCHOOL_BASE_DOMAIN", "") or "")


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "_", str(text or "").lower()).strip("_")
    return (s if s[:1].isalpha() else f"s_{s}")[:40].strip("_") or "school"


def suggest_schema(app):
    """A free schema name made from the short name (or the school name)."""
    base = slugify(app.short_name or app.school_name)
    if base in (get_public_schema_name(), "pg") or base.startswith("pg_"):
        base = f"{base}_school"
    name, n = base, 1
    while School.objects.filter(schema_name=name).exists() or SchoolApplication.objects.filter(approved_schema=name).exclude(pk=app.pk).exists():
        n += 1
        name = f"{base}_{n}"[:40]
    return name


def suggest_domain(app):
    if clean_host(app.requested_domain):
        return clean_host(app.requested_domain)
    b = base_domain()
    return f"{suggest_schema(app).replace('_', '-')}.{b}" if b else ""


def domain_problem(host, exclude_app=None):
    """Why this address cannot be used, or ''."""
    if not clean_host(host) or clean_host(host) != str(host).strip().lower():
        return "Use a plain address such as exams.school.ac.tz (no https://, no slash)."
    if Domain.objects.filter(domain=host).exists():
        return "That address already belongs to a school."
    qs = SchoolApplication.objects.filter(approved_domain=host, status__in=[SchoolApplication.APPROVED, SchoolApplication.PROVISIONING])
    if exclude_app is not None:
        qs = qs.exclude(pk=exclude_app.pk)
    return "That address is already being given to another school." if qs.exists() else ""


def schema_problem(schema, exclude_app=None):
    if not SCHEMA_RE.match(schema or "") or schema == get_public_schema_name() or schema.startswith("pg_"):
        return "The data-area name must be lowercase letters, digits and underscores, starting with a letter."
    if School.objects.filter(schema_name=schema).exists():
        return "A school with this data-area name already exists."
    qs = SchoolApplication.objects.filter(approved_schema=schema, status__in=[SchoolApplication.APPROVED, SchoolApplication.PROVISIONING])
    if exclude_app is not None:
        qs = qs.exclude(pk=exclude_app.pk)
    return "That name is already being given to another school." if qs.exists() else ""


def start_in_background(pk):
    """Run provisioning for one application without holding up the web request."""
    t = threading.Thread(target=_thread, args=(pk,), name=f"provision-{pk}", daemon=True)
    t.start()
    return t


def _thread(pk):
    try:
        provision(pk)
    finally:
        close_old_connections()


def claim(pk):
    """approved -> provisioning in one UPDATE; only one worker wins. Returns the application, or None."""
    n = SchoolApplication.objects.filter(pk=pk, status__in=[SchoolApplication.APPROVED]).update(status=SchoolApplication.PROVISIONING, error="")
    return SchoolApplication.objects.get(pk=pk) if n else None


def _create_school(app):
    school = School.objects.filter(schema_name=app.approved_schema).first()
    if school is None:
        school = School(schema_name=app.approved_schema, name=app.school_name)
        school.save()  # builds the schema and runs every tenant migration in it (about a minute)
    if not Domain.objects.filter(domain=app.approved_domain).exists():
        Domain.objects.create(domain=app.approved_domain, tenant=school, is_primary=not school.domains.exists())
    return school


# country (lower case) -> (time zone, calling code). The new school's admin can change both in Settings; this only saves a step.
REGIONS = {
    "tanzania": ("Africa/Dar_es_Salaam", "255"), "kenya": ("Africa/Nairobi", "254"), "uganda": ("Africa/Kampala", "256"),
    "rwanda": ("Africa/Kigali", "250"), "burundi": ("Africa/Bujumbura", "257"), "ethiopia": ("Africa/Addis_Ababa", "251"),
    "zambia": ("Africa/Lusaka", "260"), "zimbabwe": ("Africa/Harare", "263"), "malawi": ("Africa/Blantyre", "265"),
    "mozambique": ("Africa/Maputo", "258"), "south africa": ("Africa/Johannesburg", "27"), "nigeria": ("Africa/Lagos", "234"),
    "ghana": ("Africa/Accra", "233"),
}


def regional_defaults(country):
    """(time zone, calling code) for the country the school named, or None when it is not in the list."""
    return REGIONS.get(" ".join((country or "").lower().split()))


def _populate(app, school, password):
    """Inside the school: its name, contact details and the school administrator (must change the password at the first login)."""
    User = get_user_model()
    with schema_context(school.schema_name):
        set_identity(app.school_name, short_name=app.short_name, email=app.email, phone=app.phone, address=app.address)
        region = regional_defaults(app.country)
        if region:
            from core.models import SchoolSettings
            s = SchoolSettings.load()
            s.timezone, s.phone_dial = region
            s.save()
        user = User.objects.filter(username=app.handoff_username).first()
        if user is None:
            User.objects.create_user(app.handoff_username, password=password, role="super_admin", must_change_password=True)
        else:  # a retry after a half-finished run: the password in our hands is the one to give out
            user.set_password(password)
            user.must_change_password = True
            user.save()


def provision(pk, send_email=True):
    app = claim(pk)
    if app is None:
        return None
    try:
        app.handoff_username = app.handoff_username or "admin"
        password = get_random_string(12, ALPHABET)
        school = _create_school(app)
        _populate(app, school, password)
        app.school = school
        app.handoff_password = password
        app.status = SchoolApplication.ACTIVE
        app.save(update_fields=["school", "handoff_username", "handoff_password", "status"])
        if send_email:
            send_welcome(app)
        return app
    except Exception as e:  # keep the reason for the owner; "Try again" on the dashboard repeats it
        log.exception("provisioning application %s failed", pk)
        SchoolApplication.objects.filter(pk=pk).update(status=SchoolApplication.FAILED, error=f"{type(e).__name__}: {e}"[:900])
        return None


def web_address(app):
    return f"https://{app.approved_domain}/"


def send_welcome(app):
    """E-mail the applicant the address and first login. Erases the stored password when the mail was accepted. Returns True when sent."""
    if not app.handoff_password:
        return False
    body = (f"Hello {app.contact_name},\n\nYour school, {app.school_name}, has been approved and is ready.\n\n"
            f"Web address:  {web_address(app)}\nUsername:     {app.handoff_username}\nFirst password: {app.handoff_password}\n\n"
            "You will be asked to choose a new password the first time you sign in. Then open Staff > Settings to add your logo and contact details, "
            "create your classes, and upload your students; accounts are made automatically.\n\n"
            f"Your reference was {app.reference}. Keep this message private: it contains a password.\n")
    return _mail(app.email, f"{app.school_name}: your school is ready", body, then=lambda: _erase_password(app))


def _erase_password(app):
    SchoolApplication.objects.filter(pk=app.pk).update(handoff_password="", emailed_at=timezone.now())
    app.handoff_password = ""


def send_decision(app):
    """E-mail the applicant after a rejection or a question (best effort)."""
    if app.status == SchoolApplication.REJECTED:
        text = "Thank you for applying. We are sorry, we cannot add your school at this time."
    elif app.status == SchoolApplication.INFO:
        text = "We need a little more information before we can approve your school."
    else:
        return False
    body = f"Hello {app.contact_name},\n\n{text}\n\n{app.decision_note}\n\nCheck progress or reply with your reference {app.reference} and this e-mail address on the registration page.\n"
    return _mail(app.email, f"{app.school_name}: update on your application", body)


def notify_owner(app):
    to = [x.strip() for x in (getattr(settings, "PLATFORM_NOTIFY_EMAIL", "") or "").split(",") if x.strip()]
    if not to:
        return False
    body = (f"New school application: {app.school_name}\nContact: {app.contact_name} <{app.email}> {app.phone}\nStudents: {app.expected_students}\n"
            f"Where: {app.region} {app.country}\nReference: {app.reference}\n\nOpen Control room > School applications to decide.")
    return _mail(to, f"New school application: {app.school_name}", body)


def _mail(to, subject, body, then=None):
    try:
        sent = send_mail(subject, body, getattr(settings, "DEFAULT_FROM_EMAIL", None), [to] if isinstance(to, str) else list(to), fail_silently=False)
        if sent and then:
            then()
        return bool(sent)
    except Exception:
        log.exception("could not send e-mail to %s", to)
        return False
