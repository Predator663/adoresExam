import hmac
import ipaddress
import json
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.http import Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from rest_framework.authtoken.models import Token

from . import eye, state, words
from .middleware import has_pass
from .models import ControlEvent, SiteControl

PHRASE_TTL = 300  # seconds the typed phrase stays valid


def owner_only(view):
    @wraps(view)
    @never_cache
    def wrapper(request, *a, **kw):
        if not request.user.is_authenticated:
            return redirect(f"/django-admin/login/?next={request.path}")
        if not state.is_owner(request.user):
            return HttpResponseForbidden("Owner access only.")
        return view(request, *a, **kw)
    return wrapper


def _ip(request):
    """The visitor's address. On Render every request comes through a proxy, so REMOTE_ADDR is the proxy; the first address of
    X-Forwarded-For is the visitor. Only the owner can reach these views, so a forged header can only mislead the owner himself."""
    fwd = (request.META.get("HTTP_X_FORWARDED_FOR") or "").split(",")[0].strip()
    for cand in (fwd, (request.META.get("REMOTE_ADDR") or "").strip()):
        try:
            return str(ipaddress.ip_address(cand))
        except ValueError:
            continue
    return None


def _log(request, action, detail=""):
    ControlEvent.objects.create(who=request.user.get_username(), action=action, detail=detail[:500], ip=_ip(request))


def _new_phrase(request):
    request.session["cr_phrase"] = words.phrase()
    request.session["cr_phrase_at"] = timezone.now().timestamp()
    return request.session["cr_phrase"]


def _phrase(request):
    p, at = request.session.get("cr_phrase"), request.session.get("cr_phrase_at", 0)
    if not p or timezone.now().timestamp() - at > PHRASE_TTL:
        return _new_phrase(request)
    return p


@owner_only
def home(request):
    ctl = SiteControl.get()
    return render(request, "controlroom/home.html", {
        "ctl": ctl, "phrase": _phrase(request), "events": ControlEvent.objects.all()[:15],
        "title": "Control room: ALL schools" if state.schema() == "public" else f"Control room: {getattr(request.tenant, 'name', '') or state.schema()}",
        "owners": sorted(state.owners()) or ["any superuser"],
        "events_url": eye.admin_url(ControlEvent), "pending_applications": _pending(),
    })


@owner_only
@require_POST
def enable_maintenance(request):
    expected = request.session.get("cr_phrase", "")
    typed = " ".join((request.POST.get("phrase") or "").lower().split())
    fresh = timezone.now().timestamp() - request.session.get("cr_phrase_at", 0) <= PHRASE_TTL
    _new_phrase(request)  # one try per phrase: a wrong or used phrase is never reusable
    if not (expected and fresh and hmac.compare_digest(typed.encode(), expected.encode())):
        _log(request, "enable_refused", "wrong or expired confirmation phrase")
        messages.error(request, "The words did not match (or took too long). A new set of words is shown - the site is still ONLINE.")
        return redirect("controlroom:home")
    ctl = SiteControl.get()
    ctl.maintenance, ctl.started_at, ctl.started_by = True, timezone.now(), request.user.get_username()
    ctl.message = (request.POST.get("message") or "").strip()[:300]
    ctl.back_at = (request.POST.get("back_at") or "").strip()[:80]
    ctl.save()
    state.reset_cache()
    kicked = 0
    if request.POST.get("logout_all"):
        keep = request.session.session_key
        for s in Session.objects.exclude(session_key=keep):
            s.delete()
        kicked = Token.objects.exclude(user=request.user).delete()[0]  # the web app's logins: one token per signed-in person
    _log(request, "maintenance_on", f"message={ctl.message!r} back_at={ctl.back_at!r} tokens_cleared={kicked}")
    messages.warning(request, "Site is now in MAINTENANCE. Only you can get in." + (f" {kicked} logins signed out." if kicked else ""))
    return redirect("controlroom:home")


@owner_only
@require_POST
def disable_maintenance(request):
    ctl = SiteControl.get()
    ctl.maintenance = False
    ctl.save()
    state.reset_cache()
    _log(request, "maintenance_off")
    messages.success(request, "Site is back ONLINE for everyone.")
    return redirect("controlroom:home")


@owner_only
def god_eye(request):
    return render(request, "controlroom/eye.html", {"title": "God's Eye"})


@owner_only
def eye_data(request):
    return JsonResponse(eye.snapshot())


@owner_only
def models_index(request):
    return render(request, "controlroom/models.html", {"title": "Every table", "items": eye.counts()})


@owner_only
def model_rows(request, label):
    m = eye.get_model(label)
    if not m:
        raise Http404
    try:
        page = int(request.GET.get("page", 1))
    except ValueError:
        page = 1
    q = request.GET.get("q", "")
    data = eye.browse(m, q, page)
    return render(request, "controlroom/rows.html", {"title": str(m._meta.verbose_name_plural).title(), "label": label, "q": q, "admin_url": eye.admin_url(m), **data})


@never_cache
def site_status(request):
    """Public. The web app asks this to decide whether to show the maintenance screen. 'blocked' is False for the owner."""
    on, message, back_at = state.current()
    return JsonResponse({"maintenance": on, "blocked": bool(on and not has_pass(request)),
                         "message": message if on else "", "back_at": back_at if on else ""})


# ---------------------------------------------------------------------------------------------- school applications (platform owner only)
def _pending():
    """How many applications wait for the owner (the red number in the menu). 0 inside a school or before the table exists."""
    try:
        if state.schema() != "public":
            return 0
        from schools.models import SchoolApplication
        return SchoolApplication.objects.filter(status="pending").count()
    except Exception:
        return 0


def _platform_only(request):
    if state.schema() != "public":
        raise Http404("School applications are managed on the platform address, not inside a school.")


@owner_only
def applications(request):
    _platform_only(request)
    from django.db.models import Count, Q
    from schools.models import SchoolApplication as A
    tab = request.GET.get("tab") or "pending"
    groups = {"pending": [A.PENDING], "info": [A.INFO], "setup": [A.APPROVED, A.PROVISIONING], "active": [A.ACTIVE], "rejected": [A.REJECTED], "failed": [A.FAILED]}
    counts = A.objects.aggregate(**{k: Count("pk", filter=Q(status__in=v)) for k, v in groups.items()})
    qs = A.objects.filter(status__in=groups.get(tab, groups["pending"]))
    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(Q(school_name__icontains=q) | Q(email__icontains=q) | Q(contact_name__icontains=q) | Q(reference__iexact=q) | Q(region__icontains=q))
    return render(request, "controlroom/applications.html", {"title": "School applications", "pending_applications": counts["pending"], "rows": qs[:200], "counts": counts, "tab": tab, "q": q,
                                                              "tabs": [("pending", "Waiting"), ("info", "Asked for more"), ("setup", "Setting up"), ("active", "Active"), ("failed", "Failed"), ("rejected", "Rejected")]})


@owner_only
def overview(request):
    """How many schools are really in use, and how many students they have in all, by gender and per school."""
    _platform_only(request)
    import csv
    from . import stats
    data = stats.collect(force=request.GET.get("refresh") == "1")
    if request.GET.get("format") == "csv":
        _log(request, "overview.csv", f"{len(data['rows'])} schools")
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = f'attachment; filename="schools-overview-{timezone.now():%Y-%m-%d}.csv"'
        w = csv.writer(resp)
        w.writerow(stats.CSV_HEAD)
        w.writerows(stats.csv_rows(data))
        return resp
    return render(request, "controlroom/overview.html", {"title": "Schools overview", "pending_applications": _pending(), "data": data})


def _detail_ctx(app, **extra):
    from schools import provision
    ctx = {"title": f"Application: {app.school_name}", "pending_applications": _pending(), "a": app, "suggest_domain": app.approved_domain or provision.suggest_domain(app),
           "suggest_schema": app.approved_schema or provision.suggest_schema(app), "base_domain": provision.base_domain(), "can_approve": app.status in ("pending", "info_needed", "failed"),
           "mail_on": bool(getattr(settings, "EMAIL_HOST", ""))}
    ctx.update(extra)
    return ctx


@owner_only
def application(request, pk):
    _platform_only(request)
    from schools.models import SchoolApplication as A
    app = A.objects.filter(pk=pk).first()
    if app is None:
        raise Http404
    return render(request, "controlroom/application.html", _detail_ctx(app))


@owner_only
@require_POST
def application_decide(request, pk):
    _platform_only(request)
    from schools import provision
    from schools.models import SchoolApplication as A
    app = A.objects.filter(pk=pk).first()
    if app is None:
        raise Http404
    action, note = request.POST.get("action", ""), (request.POST.get("note") or "").strip()[:1500]
    back = redirect("controlroom:application", pk=app.pk)
    who = request.user.get_username()

    if action == "approve":
        if app.status not in (A.PENDING, A.INFO, A.FAILED):
            messages.error(request, "This application cannot be approved now.")
            return back
        domain, schema = (request.POST.get("domain") or "").strip().lower(), (request.POST.get("schema") or "").strip().lower()
        bad = provision.domain_problem(domain, app) or provision.schema_problem(schema, app)
        if bad:
            messages.error(request, bad)
            return back
        app.approved_domain, app.approved_schema, app.decision_note = domain, schema, note
        app.status, app.decided_at, app.decided_by = A.APPROVED, timezone.now(), who
        app.save()
        _log(request, "school_approved", f"{app.school_name} -> {domain} ({schema})")
        provision.start_in_background(app.pk)
        messages.success(request, "Approved. The school is being built now; this takes about a minute. Refresh this page to see it finish.")
    elif action in ("reject", "ask"):
        if len(note) < 3:
            messages.error(request, "Write the reason or the question: the applicant will read it.")
            return back
        if app.status not in (A.PENDING, A.INFO):
            messages.error(request, "This application cannot be changed now.")
            return back
        app.status = A.REJECTED if action == "reject" else A.INFO
        app.decision_note, app.decided_at, app.decided_by = note, timezone.now(), who
        app.save()
        _log(request, "school_rejected" if action == "reject" else "school_asked_info", app.school_name)
        sent = provision.send_decision(app)
        messages.success(request, "Saved. " + ("The applicant was e-mailed." if sent else "They will see it on the status page (no e-mail was sent)."))
    elif action == "retry":
        if app.status != A.FAILED:
            return back
        app.status = A.APPROVED
        app.save(update_fields=["status"])
        _log(request, "school_retry", app.school_name)
        provision.start_in_background(app.pk)
        messages.success(request, "Trying again.")
    elif action == "resend":
        ok = app.status == A.ACTIVE and provision.send_welcome(app)
        messages.success(request, "E-mail sent. The stored password was erased.") if ok else messages.error(request, "Could not e-mail it (is EMAIL_HOST set?). Use \"Show the first login\" and give it to the school yourself.")
    elif action == "reveal":
        if app.status != A.ACTIVE or not app.handoff_password:
            messages.error(request, "There is no first login to show (it was e-mailed or already shown).")
            return back
        shown = {"u": app.handoff_username, "p": app.handoff_password}
        A.objects.filter(pk=app.pk).update(handoff_password="")  # shown once, then erased
        app.handoff_password = ""
        _log(request, "school_login_shown", app.school_name)
        return render(request, "controlroom/application.html", _detail_ctx(app, shown=shown))
    return back
