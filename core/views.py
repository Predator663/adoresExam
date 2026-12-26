import io
import re
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.decorators import api_view, authentication_classes, parser_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from accounts.models import THEMES
from accounts.permissions import IsAdminRole
from . import i18n
from . import grading
from .pagination import page_params, wants_page
from .models import AuditLog, PageVisit, Presence, SchoolSettings, audit
from . import pagevisits
from .presence import ONLINE_SECONDS, record as record_presence

ONLINE_WINDOW_SECONDS = 90
_IDS_KEY, _COUNT_KEY = "online:student_ids", "online:count"


def _heartbeat_key(uid):
    return f"online:{uid}"


def _student_ids():
    """Ids of students who can be online. Cached for two minutes so a heartbeat does not hit the database."""
    ids = cache.get(_IDS_KEY)
    if ids is None:
        from accounts.models import User
        ids = list(User.objects.filter(role=User.Role.STUDENT, is_active=True, is_archived=False).values_list("pk", flat=True))
        cache.set(_IDS_KEY, ids, 120)
    return ids


def online_ids(extra=()):
    """User ids with a heartbeat in the last 90 seconds (used by the admin live monitor).
    One cache key per student, so 500 heartbeats in the same second never overwrite each other."""
    ids = set(_student_ids()) | set(extra)
    seen = cache.get_many([_heartbeat_key(i) for i in ids])
    now_ts = timezone.now().timestamp()
    return {int(k.split(":")[1]) for k, ts in seen.items() if now_ts - ts <= ONLINE_WINDOW_SECONDS}


@api_view(["POST", "GET"])
def presence(request):
    """POST = heartbeat from a logged-in student (call every ~30s). GET/POST both return the
    number only (BR-08). Needs a cache shared by all server processes (Redis, see REDIS_URL)."""
    if request.method == "POST":
        cache.set(_heartbeat_key(request.user.pk), timezone.now().timestamp(), ONLINE_WINDOW_SECONDS + 30)
        record_presence(request)  # who and on what device, for the administrator's "Who is online" page
    count = cache.get(_COUNT_KEY)
    if count is None or request.method == "POST" and request.user.pk not in _student_ids():
        count = len(online_ids(extra=[request.user.pk]))
        cache.set(_COUNT_KEY, count, 5)  # at most one count every 5 seconds, however many students ask
    return Response({"online": count})


@api_view(["GET"])
@permission_classes([IsAdminRole])
def online_now(request):
    """Administrators only: everyone whose app was open in the last 24 hours, who is online right now, and on what device."""
    from collections import Counter
    now = timezone.now()
    rows = list(Presence.objects.filter(last_seen__gte=now - timedelta(hours=24), user__is_active=True)
                .select_related("user", "user__school_class").order_by("-last_seen")[:1500])
    ips = Counter(p.ip for p in rows if p.ip and now - p.last_seen <= timedelta(seconds=ONLINE_SECONDS))
    people = []
    for p in rows:
        u, ago = p.user, int((now - p.last_seen).total_seconds())
        online = ago <= ONLINE_SECONDS
        c = u.school_class
        people.append({
            "id": u.pk, "username": u.username, "name": u.get_full_name() or u.username, "role": u.role,
            "class": f"{c.name} {c.stream}".strip() if c else "", "online": online, "last_seen": p.last_seen, "seconds_ago": ago,
            "session_minutes": int((p.last_seen - p.session_start).total_seconds() // 60) if online else None,
            "ip": p.ip, "same_ip": ips.get(p.ip, 0) if online else 0,
            "browser": f"{p.browser} {p.browser_version}".strip(), "os": f"{p.os} {p.os_version}".strip(), "browser_name": p.browser, "os_name": p.os,
            "device_type": p.device_type, "device": p.device, "screen": p.screen, "connection": p.connection,
            "language": p.language, "installed": p.standalone, "page": p.page,
        })
    on = [x for x in people if x["online"]]
    top = lambda key, n=6: [{"name": k or "Unknown", "count": v} for k, v in Counter(x[key] for x in on).most_common(n)]
    roles = Counter("admin" if x["role"] in ("admin", "super_admin") else x["role"] for x in on)
    classes = Counter(x["class"] for x in on if x["role"] == "student" and x["class"])
    return Response({
        "window_seconds": ONLINE_SECONDS, "server_time": now,
        "counts": {"online": len(on), "students": roles["student"], "teachers": roles["teacher"], "admins": roles["admin"],
                   "mobile": sum(x["device_type"] == "mobile" for x in on), "tablet": sum(x["device_type"] == "tablet" for x in on),
                   "desktop": sum(x["device_type"] == "desktop" for x in on), "installed": sum(bool(x["installed"]) for x in on),
                   "active_today": len(people)},
        "browsers": top("browser_name"), "systems": top("os_name"),
        "classes": [{"name": k, "count": v} for k, v in classes.most_common(8)],
        "connections": top("connection"), "people": people,
    })


SETTINGS_FIELDS = [
    "school_name", "short_name", "contact_email", "contact_phone", "address", "result_delay_minutes", "late_entry_minutes", "question_approval_required",
    "show_class_position", "leaderboard_enabled", "grade_scale", "rules_text", "default_theme", "default_language", "festive_theme",
    "proximity_alert_meters", "proximity_lock_enabled", "leave_lock_enabled", "leave_lock_limit",
    "practice_default_count", "student_photos_enabled", "screen_protection",
    "timezone", "phone_dial", "level_label", "level_max",
]


# SECURITY: anti-cheat thresholds are for administrators only; a student who knows the distance or the leave limit can game them.
ADMIN_ONLY_FIELDS = {"proximity_alert_meters", "proximity_lock_enabled", "leave_lock_enabled", "leave_lock_limit"}


def _settings_payload(s, admin=True):
    d = {f: getattr(s, f) for f in SETTINGS_FIELDS if admin or f not in ADMIN_ONLY_FIELDS}
    d["logo_url"] = s.logo.url if s.logo else None
    return d


def clean_settings(data):
    """Validate an admin PATCH. Returns (clean_values, errors)."""
    clean, errors = {}, {}
    for name, lo, hi in (("result_delay_minutes", 0, 1440), ("late_entry_minutes", 0, 180)):
        if name in data:
            try:
                v = int(data[name])
            except (TypeError, ValueError):
                errors[name] = "Enter a whole number."
                continue
            if not lo <= v <= hi:
                errors[name] = f"Enter a number from {lo} to {hi}."
            else:
                clean[name] = v
    if "timezone" in data:
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo(str(data["timezone"]).strip())
            clean["timezone"] = str(data["timezone"]).strip()
        except Exception:
            errors["timezone"] = "Choose a valid time zone, for example Africa/Nairobi."
    if "phone_dial" in data:
        dial = re.sub(r"\D", "", str(data["phone_dial"] or ""))
        if 1 <= len(dial) <= 4:
            clean["phone_dial"] = dial
        else:
            errors["phone_dial"] = "Enter the country calling code, for example 255 or 254."
    if "level_label" in data:
        label = re.sub(r"\s+", " ", str(data["level_label"] or "")).strip()
        if 1 <= len(label) <= 20:
            clean["level_label"] = label
        else:
            errors["level_label"] = "Enter a short word such as Form, Grade or Year."
    if "level_max" in data:
        try:
            v = int(data["level_max"])
        except (TypeError, ValueError):
            v = -1
        if 1 <= v <= 13:
            clean["level_max"] = v
        else:
            errors["level_max"] = "Enter a number from 1 to 13."
    if "proximity_alert_meters" in data:
        try:
            v = float(data["proximity_alert_meters"])
            if v != v:
                raise ValueError
        except (TypeError, ValueError):
            errors["proximity_alert_meters"] = "Enter a distance in metres."
        else:
            if not 1 <= v <= 500:
                errors["proximity_alert_meters"] = "Enter a distance from 1 to 500 metres."
            else:
                clean["proximity_alert_meters"] = round(v, 1)
    if "leave_lock_limit" in data:
        try:
            if isinstance(data["leave_lock_limit"], bool):
                raise ValueError
            v = int(data["leave_lock_limit"])
        except (TypeError, ValueError):
            errors["leave_lock_limit"] = "Enter a whole number."
        else:
            if not 0 <= v <= 50:
                errors["leave_lock_limit"] = "Enter a number from 0 to 50."
            else:
                clean["leave_lock_limit"] = v
    if "practice_default_count" in data:
        if isinstance(data["practice_default_count"], int) and not isinstance(data["practice_default_count"], bool) and data["practice_default_count"] in (5, 10, 15, 20):
            clean["practice_default_count"] = data["practice_default_count"]
        else:
            errors["practice_default_count"] = "Choose 5, 10, 15 or 20."
    for name in ("question_approval_required", "show_class_position", "leaderboard_enabled", "proximity_lock_enabled", "leave_lock_enabled", "student_photos_enabled"):
        if name in data:
            if isinstance(data[name], bool):
                clean[name] = data[name]
            else:
                errors[name] = "Must be true or false."
    if "screen_protection" in data:
        if data["screen_protection"] in ("off", "exams", "all"):
            clean["screen_protection"] = data["screen_protection"]
        else:
            errors["screen_protection"] = "Choose off, exams or all."
    if "school_name" in data:
        v = str(data["school_name"]).strip()
        if not v or len(v) > 200:
            errors["school_name"] = "Enter the school name (up to 200 characters)."
        else:
            clean["school_name"] = v
    for name, limit in (("short_name", 40), ("contact_email", 120), ("contact_phone", 40), ("address", 200)):
        if name in data:
            v = str(data[name] or "").strip()
            if len(v) > limit:
                errors[name] = f"Up to {limit} characters."
            else:
                clean[name] = v
    if "rules_text" in data:
        clean["rules_text"] = str(data["rules_text"])[:5000]
    if "default_theme" in data:
        if data["default_theme"] in THEMES:
            clean["default_theme"] = data["default_theme"]
        else:
            errors["default_theme"] = "Unknown theme."
    if "default_language" in data:
        if data["default_language"] in ("en", "sw"):
            clean["default_language"] = data["default_language"]
        else:
            errors["default_language"] = "Choose en or sw."
    if "festive_theme" in data:
        if data["festive_theme"] in ("off", "auto", "christmas", "newyear"):
            clean["festive_theme"] = data["festive_theme"]
        else:
            errors["festive_theme"] = "Choose off, auto, christmas or newyear."
    if "grade_scale" in data:
        problems = grading.validate_scale(data["grade_scale"])
        if problems:
            errors["grade_scale"] = problems
        else:
            clean["grade_scale"] = grading.normalize_scale(data["grade_scale"])  # GRD-04 / RES-07
    return clean, errors


def festive_now(s):
    """The theme on screen today. "auto": Christmas 1-30 December, New Year 31 December to 7 January (school's own date)."""
    if s.festive_theme != "auto":
        return s.festive_theme
    try:
        today = timezone.localtime(timezone=ZoneInfo(s.timezone))
    except (KeyError, ValueError):
        today = timezone.localtime()
    if today.month == 12:
        return "christmas" if today.day <= 30 else "newyear"
    return "newyear" if today.month == 1 and today.day <= 7 else "off"


def brand_of(s):
    """What the web app shows as the school's identity. Used before login too (see `branding`)."""
    name = s.school_name.strip()
    short = (s.short_name or "").strip() or (name.split() or [""])[0]
    return {
        "school_name": name, "short_name": short, "contact_email": s.contact_email, "contact_phone": s.contact_phone,
        "address": s.address, "logo_url": s.logo.url if s.logo else None,
        "festive_theme": festive_now(s), "default_theme": s.default_theme, "default_language": s.default_language,
        "timezone": s.timezone, "phone_dial": s.phone_dial, "level_label": s.level_label, "level_max": s.level_max,
    }


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def branding(request):
    """Public (the login page needs it): the name, logo and contact details of the school this web address belongs to."""
    return Response(brand_of(SchoolSettings.load()))


@api_view(["GET", "PATCH"])
def school_settings(request):
    s = SchoolSettings.load()
    if request.method == "PATCH":
        if not IsAdminRole().has_permission(request, None):
            return Response({"detail": "Not allowed."}, status=403)
        clean, errors = clean_settings(request.data)
        if errors:
            return Response({"detail": "Some settings are not valid.", "errors": errors}, status=400)
        for f, v in clean.items():
            setattr(s, f, v)
        s.save()
        audit(request.user, "settings.update", 1, fields=sorted(clean))
    return Response(_settings_payload(s, IsAdminRole().has_permission(request, None)))


@api_view(["POST"])
@parser_classes([MultiPartParser])
@permission_classes([IsAdminRole])
def settings_logo(request):
    """ADM-09: school logo. Resized and stored as PNG."""
    from core.images import BadImage, open_image

    f = request.FILES.get("logo")
    if not f:
        return Response({"detail": "Please choose an image."}, status=400)
    if f.size > 5 * 1024 * 1024:
        return Response({"detail": "Image is too large (max 5 MB)."}, status=400)
    try:
        img = open_image(f)
    except BadImage as e:
        return Response({"detail": str(e)}, status=400)
    img.thumbnail((512, 512))
    buf = io.BytesIO()
    img.convert("RGBA").save(buf, format="PNG")
    s = SchoolSettings.load()
    s.logo.save("logo.png", ContentFile(buf.getvalue()), save=True)
    audit(request.user, "settings.logo", 1)
    return Response({"logo_url": s.logo.url})


@api_view(["GET"])
def audit_log(request):
    """ADM-10. Filters: actor (username), action (prefix), from / to (YYYY-MM-DD); paging: limit, offset."""
    if not IsAdminRole().has_permission(request, None):
        return Response({"detail": "Not allowed."}, status=403)
    p = request.query_params
    qs = AuditLog.objects.select_related("actor__school_class")
    if p.get("class"):  # what students of this class did (staff have no class)
        qs = qs.filter(actor__school_class_id=p["class"])
    if p.get("actor"):
        qs = qs.filter(actor__username__iexact=p["actor"])
    if p.get("action"):
        qs = qs.filter(action__startswith=p["action"])
    for word in (p.get("q") or "").split():  # every word must appear in the person, the action, the target or the details
        qs = qs.filter(Q(actor__username__icontains=word) | Q(actor__first_name__icontains=word) | Q(actor__last_name__icontains=word)
                       | Q(action__icontains=word) | Q(target__icontains=word) | Q(detail__icontains=word))
    for key, lookup in (("from", "created_at__date__gte"), ("to", "created_at__date__lte")):
        try:
            d = parse_date(p.get(key, ""))
        except ValueError:
            d = None
        if d:
            qs = qs.filter(**{lookup: d})
    total = qs.count()
    page = pages = None
    if wants_page(request):
        page, limit = page_params(request, 25)
        pages = max(1, -(-total // limit))
        page = min(page, pages)
        offset = (page - 1) * limit
    else:
        try:
            limit = max(1, min(int(p.get("limit", 100)), 500))
            offset = max(0, int(p.get("offset", 0)))
        except ValueError:
            limit, offset = 100, 0
    return Response({
        "count": total,
        **({"page": page, "pages": pages, "page_size": limit} if page else {}),
        "results": [
            {"at": r.created_at, "actor": getattr(r.actor, "username", None), "action": r.action,
             "target": r.target, "detail": r.detail,
             "class": str(r.actor.school_class) if r.actor and r.actor.school_class_id else ""}
            for r in qs[offset:offset + limit]
        ],
    })


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def i18n_catalog(request, lang):
    """ACC-08: server-side English or Swahili text, badge and level names, for the app to use. Public, no secrets."""
    return Response(i18n.catalog_for(lang))


# ---------------------------------------------------------------- screen protection log
@api_view(["POST"])
def screen_capture_log(request):
    """The student's app reports that she pressed Print Screen, a screenshot shortcut or Print while the screen blur was on. Logged for the
    administrator's review (an attempt, never proof of anything). At most one entry every 5 seconds per student."""
    if request.user.role != "student" or SchoolSettings.load().screen_protection == "off":
        return Response(status=204)
    if not cache.add(f"sg:{request.user.pk}", 1, 5):
        return Response(status=204)
    what = str(request.data.get("kind") or "key")[:20] if hasattr(request.data, "get") else "key"
    audit(request.user, "screen.capture", request.user.pk, kind=what, path=pagevisits.normalise(request.data.get("path") if hasattr(request.data, "get") else ""))
    return Response(status=204)


# ---------------------------------------------------------------- page visits (which screens students open, and for how long)
@api_view(["POST"])
def page_visits_in(request):
    """The app sends a student's finished screen visits in small batches. Only students are logged; everyone else gets a quiet 204.
    At most one upload every 3 seconds per person (a retry after a failed upload is fine, rows carry their own id)."""
    if request.user.role != "student":
        return Response(status=204)
    if not cache.add(f"pv:w:{request.user.pk}", 1, 3):
        return Response({"detail": "Too many uploads."}, status=429)
    n = pagevisits.record(request, request.data.get("visits") if hasattr(request.data, "get") else None)
    return Response({"saved": n})


def _visit_qs(request):
    p = request.query_params
    qs = PageVisit.objects.select_related("user__school_class")
    if p.get("class"):
        qs = qs.filter(user__school_class_id=p["class"])
    if p.get("user", "").isdigit():
        qs = qs.filter(user_id=int(p["user"]))
    for word in (p.get("q") or "").split():
        qs = qs.filter(Q(user__username__icontains=word) | Q(user__first_name__icontains=word) | Q(user__last_name__icontains=word))
    if p.get("screen"):
        qs = qs.filter(screen=p["screen"])
    if p.get("path"):
        qs = qs.filter(path__icontains=p["path"].strip()[:60])
    if p.get("device") in ("mobile", "tablet", "desktop"):
        qs = qs.filter(device_type=p["device"])
    if p.get("installed") in ("1", "0"):
        qs = qs.filter(standalone=p["installed"] == "1")
    try:
        if int(p.get("min_seconds", 0)) > 0:
            qs = qs.filter(seconds__gte=int(p["min_seconds"]))
    except ValueError:
        pass
    for key, lookup in (("from", "entered_at__date__gte"), ("to", "entered_at__date__lte")):
        try:
            d = parse_date(p.get(key, ""))
        except ValueError:
            d = None
        if d:
            qs = qs.filter(**{lookup: d})
    return qs


def _visit_row(v):
    c = v.user.school_class
    return {"id": v.pk, "at": v.entered_at, "user_id": v.user_id, "student": v.user.get_full_name() or v.user.username, "username": v.user.username,
            "class": f"{c.name} {c.stream}".strip() if c else "", "path": v.path, "screen": v.screen, "seconds": v.seconds,
            "device_type": v.device_type, "installed": v.standalone}


@api_view(["GET"])
@permission_classes([IsAdminRole])
def page_visits(request):
    """Administrators: the log of screens students opened. Filters: q (name or username), class, user, screen (exact name), path (part of the
    address), device, installed (1/0), min_seconds, from / to (YYYY-MM-DD); sort=longest; paging as the audit log; ?file=csv downloads up to 20,000 rows."""
    qs = _visit_qs(request).order_by("-seconds" if request.query_params.get("sort") == "longest" else "-entered_at", "-id")
    if request.query_params.get("file") == "csv":
        import csv
        from analytics.views import _download
        buf = io.StringIO()
        buf.write("\ufeff")  # so Excel reads the accents
        w = csv.writer(buf)
        w.writerow(["When (EAT)", "Student", "Username", "Class", "Screen", "Address", "Seconds on screen", "Device", "Installed app"])
        for v in qs[:20000]:
            r = _visit_row(v)
            w.writerow([timezone.localtime(r["at"]).strftime("%Y-%m-%d %H:%M:%S"), r["student"], r["username"], r["class"], r["screen"], r["path"],
                        r["seconds"], r["device_type"], "yes" if r["installed"] else "no"])
        audit(request.user, "export.page_visits", "", filters={k: v for k, v in request.query_params.items() if k != "file"})
        return _download(buf.getvalue().encode("utf-8"), "text/csv; charset=utf-8", f"page-visits_{timezone.localtime():%Y-%m-%d}.csv")
    total = qs.count()
    page = pages = None
    if wants_page(request):
        page, limit = page_params(request, 25)
        pages = max(1, -(-total // limit))
        page = min(page, pages)
        offset = (page - 1) * limit
    else:
        limit, offset = 100, 0
    return Response({"count": total, **({"page": page, "pages": pages, "page_size": limit} if page else {}),
                     "results": [_visit_row(v) for v in qs[offset:offset + limit]]})


@api_view(["GET"])
@permission_classes([IsAdminRole])
def page_visits_summary(request):
    """The same filters as the log, boiled down: totals, the most opened screens, the most active students and visits per day."""
    qs = _visit_qs(request)
    tot = qs.aggregate(n=Count("id"), students=Count("user", distinct=True), secs=Sum("seconds"), avg=Avg("seconds"))
    screens = [{"screen": r["screen"], "path": r["path"], "visits": r["n"], "students": r["s"], "avg_seconds": int(r["avg"] or 0)}
               for r in qs.values("screen", "path").annotate(n=Count("id"), s=Count("user", distinct=True), avg=Avg("seconds")).order_by("-n")[:10]]
    people = [{"user_id": r["user_id"], "student": f"{r['user__first_name']} {r['user__last_name']}".strip() or r["user__username"], "username": r["user__username"],
               "visits": r["n"], "seconds": int(r["secs"] or 0)}
              for r in qs.values("user_id", "user__first_name", "user__last_name", "user__username").annotate(n=Count("id"), secs=Sum("seconds")).order_by("-n")[:10]]
    from django.db.models.functions import TruncDate
    days = [{"day": r["d"], "visits": r["n"]} for r in qs.annotate(d=TruncDate("entered_at")).values("d").annotate(n=Count("id")).order_by("-d")[:31]][::-1]
    names = sorted(PageVisit.objects.values_list("screen", flat=True).distinct())
    return Response({"visits": tot["n"], "students": tot["students"], "total_seconds": int(tot["secs"] or 0), "avg_seconds": int(tot["avg"] or 0),
                     "top_screens": screens, "top_students": people, "by_day": days, "screens": names})
