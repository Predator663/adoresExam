"""Platform statistics for the owner: which schools are really in use, and how many students they have, by gender.

Every school keeps its data in its own PostgreSQL schema, so the numbers are read school by school (`schema_context`).
A pass costs about six small queries per school, so the result is kept for a few minutes (the page has a Refresh button)
and one broken school never stops the others: its row shows the error and it is left out of the totals.

Gender is optional personal data that a school may leave empty. It is counted here only as numbers, never as names.
"""
from contextlib import nullcontext  # noqa: F401  (tests replace schema_context with it)
from datetime import timedelta

from django.core.cache import cache
from django.db.models import Count, Max, Q
from django.utils import timezone
from django_tenants.utils import get_public_schema_name, schema_context

CACHE_KEY, CACHE_SECONDS = "platform_stats_v1", 300
ACTIVE_DAYS, QUIET_DAYS = 30, 90

GENDERS = ("female", "male", "other", "unset")


def _status(school, students, last_activity, active_30, now):
    """suspended | active | quiet | inactive | never. Active = a student signed in or sat an exam in the last 30 days."""
    if not school.is_active:
        return "suspended"
    if active_30:
        return "active"
    if last_activity is None:
        return "never"
    return "quiet" if last_activity >= now - timedelta(days=QUIET_DAYS) else "inactive"


def school_numbers(now=None):
    """The numbers of the school the connection is currently inside. Call within schema_context."""
    from academics.models import SchoolClass
    from accounts.models import User
    from core.models import AuditLog
    from exams.models import Attempt, Exam

    now = now or timezone.now()
    d7, d30 = now - timedelta(days=7), now - timedelta(days=ACTIVE_DAYS)
    enrolled = Q(role=User.Role.STUDENT, is_archived=False, graduated=False)
    u = User.objects.aggregate(
        students=Count("pk", filter=enrolled),
        female=Count("pk", filter=enrolled & Q(gender="female")),
        male=Count("pk", filter=enrolled & Q(gender="male")),
        other=Count("pk", filter=enrolled & Q(gender="other")),
        teachers=Count("pk", filter=Q(role=User.Role.TEACHER, is_active=True)),
        admins=Count("pk", filter=Q(role__in=[User.Role.ADMIN, User.Role.SUPER_ADMIN], is_active=True)),
    )
    # Sign-ins are recorded in the audit log (the sign-in view does not touch User.last_login).
    logins = AuditLog.objects.filter(action="login", actor__role=User.Role.STUDENT)
    login_7 = logins.filter(created_at__gte=d7).values("actor").distinct().count()
    login_30 = logins.filter(created_at__gte=d30).values("actor").distinct().count()
    last_login = logins.aggregate(m=Max("created_at"))["m"]
    a = Attempt.objects.aggregate(last=Max("started_at"), n30=Count("pk", filter=Q(started_at__gte=d30)))
    sat_30 = Attempt.objects.filter(started_at__gte=d30).values("student").distinct().count()
    last_activity = max([x for x in (last_login, a["last"]) if x], default=None)
    return {
        "students": u["students"], "female": u["female"], "male": u["male"], "other": u["other"],
        "unset": u["students"] - u["female"] - u["male"] - u["other"],
        "teachers": u["teachers"], "admins": u["admins"],
        "classes": SchoolClass.objects.count(), "exams": Exam.objects.count(),
        "login_7": login_7, "login_30": login_30, "attempts_30": a["n30"], "sat_30": sat_30,
        "last_activity": last_activity,
        "active_30": bool(login_30 or a["n30"]),
    }


def _bar(row):
    """Percent of each gender for the stacked bar of a row (they add up to 100 when there are students)."""
    n = row["students"]
    for g in GENDERS:
        row["pct_" + g] = round(100 * row[g] / n, 1) if n else 0
    return row


def collect(force=False):
    """{"rows": [...], "totals": {...}, "counts": {...}, "generated_at": datetime}. Cached for CACHE_SECONDS unless force."""
    if not force:
        hit = cache.get(CACHE_KEY)
        if hit:
            return hit
    from schools.models import Domain, School

    now = timezone.now()
    rows = []
    domains = {}
    for dm in Domain.objects.order_by("-is_primary", "pk"):
        domains.setdefault(dm.tenant_id, dm.domain)
    for school in School.objects.exclude(schema_name=get_public_schema_name()).order_by("name"):
        row = {"id": school.pk, "name": school.name or school.schema_name, "schema": school.schema_name, "domain": domains.get(school.pk, ""),
               "created": school.created_at, "suspended": not school.is_active, "error": ""}
        try:
            with schema_context(school.schema_name):
                row.update(school_numbers(now))
            row["status"] = _status(school, row["students"], row["last_activity"], row["active_30"], now)
        except Exception as e:  # a school whose schema is missing or half-built must not hide the others
            row.update({"error": f"{type(e).__name__}: {e}"[:200], "status": "error", "students": 0, "female": 0, "male": 0, "other": 0, "unset": 0,
                        "teachers": 0, "admins": 0, "classes": 0, "exams": 0, "login_7": 0, "login_30": 0, "attempts_30": 0, "sat_30": 0,
                        "last_activity": None, "active_30": False})
        rows.append(_bar(row))
    good = [r for r in rows if not r["error"]]
    totals = {k: sum(r[k] for r in good) for k in ("students", "female", "male", "other", "unset", "teachers", "admins", "classes", "exams", "login_7", "login_30", "sat_30")}
    totals["students_in_active_schools"] = sum(r["students"] for r in good if r["status"] == "active")
    _bar(totals)
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("active", "quiet", "inactive", "never", "suspended", "error")}
    counts["schools"] = len(rows)
    out = {"rows": rows, "totals": totals, "counts": counts, "generated_at": now}
    cache.set(CACHE_KEY, out, CACHE_SECONDS)
    return out


CSV_HEAD = ["school", "schema", "address", "status", "students", "female", "male", "other", "gender not set", "teachers", "admins", "classes", "exams",
            "students signed in (7 days)", "students signed in (30 days)", "exam sittings (30 days)", "last activity", "created"]


def csv_rows(data):
    for r in data["rows"]:
        yield [r["name"], r["schema"], r["domain"], r["status"], r["students"], r["female"], r["male"], r["other"], r["unset"], r["teachers"], r["admins"],
               r["classes"], r["exams"], r["login_7"], r["login_30"], r["attempts_30"],
               r["last_activity"].strftime("%Y-%m-%d %H:%M") if r["last_activity"] else "", r["created"].strftime("%Y-%m-%d") if r["created"] else ""]
    t = data["totals"]
    yield ["TOTAL", "", "", "", t["students"], t["female"], t["male"], t["other"], t["unset"], t["teachers"], t["admins"], t["classes"], t["exams"], t["login_7"], t["login_30"], "", "", ""]
