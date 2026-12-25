class SecurityHeadersMiddleware:
    """Extra response headers. The JSON API never needs scripts, frames or images, so a strict policy costs nothing.
    (The web app is static files served by the host: see frontend/public/_headers for its policy.)"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        resp = self.get_response(request)
        resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), payment=(), usb=()")
        if request.path.startswith("/api/"):
            resp.headers.setdefault("Cache-Control", "no-store")
            if resp.headers.get("Content-Type", "").startswith("application/json"):  # not on PDFs: a strict policy stops browsers from showing them
                resp.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        return resp


class SchoolTimezoneMiddleware:
    """Dates and times follow the school's own time zone (Settings), not one fixed for the whole site.
    Runs after SchoolMiddleware (which has chosen the school). On the platform side there is no school: the default zone is used."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.db import connection
        from django.utils import timezone

        zone = None
        try:
            if connection.schema_name != "public":
                from core.models import SchoolSettings
                zone = SchoolSettings.load().timezone or None
        except Exception:
            zone = None  # never let a settings problem stop a request
        try:
            if zone:
                timezone.activate(zone)
            else:
                timezone.deactivate()
        except Exception:
            timezone.deactivate()
        try:
            return self.get_response(request)
        finally:
            timezone.deactivate()
