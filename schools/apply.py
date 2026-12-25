"""The public side of school sign-up: no login, no school (these paths always run on the PLATFORM, see schools/middleware.py).

  POST /api/platform/apply/    a school applies                    -> {reference, status}
  POST /api/platform/status/   {reference, email}                  -> where the application stands (never a password)
  POST /api/platform/reply/    {reference, email, reply}           -> answer a question from the platform owner
Limits: a few applications per address per hour, a hidden "website" field that people never fill, one open application per e-mail.
"""
import re

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils.crypto import get_random_string
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle

from . import provision
from .middleware import clean_host
from .models import Domain, SchoolApplication

OPEN = [SchoolApplication.PENDING, SchoolApplication.INFO, SchoolApplication.APPROVED, SchoolApplication.PROVISIONING]
APPLY_LIMIT, STATUS_LIMIT, WINDOW = 5, 60, 3600
REF_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def _ip(request):
    return BaseThrottle().get_ident(request)[:45]


def _limited(request, scope, limit):
    key = f"signup:{scope}:{_ip(request)}"
    n = cache.get(key, 0)
    if n >= limit:
        return True
    cache.set(key, n + 1, WINDOW)
    return False


def _err(message, status=400, **extra):
    return Response({"detail": message, **extra}, status=status)


def _text(data, name, maxlen, required=False):
    v = re.sub(r"\s+", " ", str(data.get(name) or "")).strip()[:maxlen]
    if required and not v:
        raise ValueError(name)
    return v


def public_view(f):
    return api_view(["POST"])(authentication_classes([])(permission_classes([AllowAny])(f)))


LABELS = {"school_name": "the school's name", "contact_name": "your name", "email": "an e-mail address", "phone": "a phone number"}


@public_view
def apply(request):
    d = request.data if hasattr(request.data, "get") else {}
    if str(d.get("website") or "").strip():  # a robot filled the hidden field: pretend it worked
        return Response({"reference": "XXXXXXXX", "status": "pending"}, status=201)
    if _limited(request, "apply", APPLY_LIMIT):
        return _err("Too many applications from this connection. Please try again later.", 429)
    try:
        school_name = _text(d, "school_name", 200, True)
        contact_name = _text(d, "contact_name", 120, True)
        email = _text(d, "email", 120, True).lower()
        phone = _text(d, "phone", 40, True)
    except ValueError as e:
        return _err(f"Please give {LABELS.get(str(e), str(e))}.", field=str(e))
    if len(school_name) < 3:
        return _err("The school's name is too short.", field="school_name")
    try:
        validate_email(email)
    except ValidationError:
        return _err("That e-mail address does not look right.", field="email")
    if len(re.sub(r"\D", "", phone)) < 7:
        return _err("That phone number does not look right.", field="phone")
    if d.get("agree") not in (True, "true", "1", 1, "on"):
        return _err("Please accept the terms to continue.", field="agree")
    try:
        students = int(d.get("expected_students") or 0)
    except (TypeError, ValueError):
        return _err("The number of students must be a number.", field="expected_students")
    if not 0 <= students <= 100000:
        return _err("The number of students looks wrong.", field="expected_students")
    domain = ""
    if str(d.get("requested_domain") or "").strip():
        domain = clean_host(d.get("requested_domain"))
        if not domain or "." not in domain:
            return _err("The web address must look like exams.myschool.ac.tz (or leave it empty).", field="requested_domain")
        if Domain.objects.filter(domain=domain).exists() or SchoolApplication.objects.filter(requested_domain=domain, status__in=OPEN).exists():
            return _err("That web address is already taken.", field="requested_domain")
    mine = SchoolApplication.objects.filter(email=email, status__in=OPEN).first()
    if mine:
        return _err("You already have an application waiting. Use the status page with your reference.", 409, reference_hint=mine.reference[:2] + "******")
    if SchoolApplication.objects.filter(school_name__iexact=school_name, status__in=OPEN + [SchoolApplication.ACTIVE]).exists():
        return _err("A school with this name has already applied. If this is your school, write to us with your reference or contact the platform owner.", 409)
    for _ in range(5):
        ref = get_random_string(8, REF_ALPHABET)
        if not SchoolApplication.objects.filter(reference=ref).exists():
            break
    app = SchoolApplication.objects.create(
        reference=ref, school_name=school_name, short_name=_text(d, "short_name", 40), school_type=_text(d, "school_type", 60), country=_text(d, "country", 60),
        region=_text(d, "region", 80), address=_text(d, "address", 200), contact_name=contact_name, contact_role=_text(d, "contact_role", 80), email=email, phone=phone,
        expected_students=students, levels=_text(d, "levels", 200), requested_domain=domain, message=str(d.get("message") or "").strip()[:1500], submitted_ip=_ip(request))
    provision.notify_owner(app)
    return Response({"reference": app.reference, "status": app.status}, status=201)


def _find(d):
    ref, email = str(d.get("reference") or "").strip().upper(), str(d.get("email") or "").strip().lower()
    if not ref or not email:
        return None
    return SchoolApplication.objects.filter(reference=ref, email=email).first()


def _view(app):
    out = {"reference": app.reference, "status": app.status, "status_text": app.get_status_display(), "school_name": app.school_name,
           "submitted_at": app.submitted_at, "note": app.decision_note if app.status in (SchoolApplication.INFO, SchoolApplication.REJECTED) else ""}
    if app.status == SchoolApplication.ACTIVE:
        out["address"] = provision.web_address(app)
        out["emailed"] = bool(app.emailed_at)
        out["credentials_note"] = ("Your first login was sent to your e-mail address." if app.emailed_at else
                                   "Your first login will be given to you by the platform owner (we could not e-mail it).")
    return out


@public_view
def status(request):
    if _limited(request, "status", STATUS_LIMIT):
        return _err("Too many checks. Please wait a little.", 429)
    app = _find(request.data)
    if app is None:  # the same answer for a wrong reference and a wrong e-mail
        return _err("We could not find an application with that reference and e-mail.", 404)
    return Response(_view(app))


@public_view
def reply(request):
    if _limited(request, "status", STATUS_LIMIT):
        return _err("Too many tries. Please wait a little.", 429)
    app = _find(request.data)
    if app is None:
        return _err("We could not find an application with that reference and e-mail.", 404)
    if app.status != SchoolApplication.INFO:
        return _err("This application is not waiting for more information.", 409)
    text = str(request.data.get("reply") or "").strip()[:2000]
    if len(text) < 3:
        return _err("Please write your answer.", field="reply")
    app.reply, app.status = text, SchoolApplication.PENDING
    app.save(update_fields=["reply", "status"])
    provision.notify_owner(app)
    return Response(_view(app))
