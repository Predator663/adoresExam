import os
import sys
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent
TESTING = len(sys.argv) > 1 and sys.argv[1] == "test"
# `manage.py runserver` is the developer's own computer: plain http, no HTTPS. Production runs under gunicorn,
# so it is never treated as development unless DJANGO_DEBUG=1 is set on purpose.
RUNSERVER = len(sys.argv) > 1 and sys.argv[1] == "runserver"

DEFAULT_SECRET_KEY = "dev-insecure-change-me"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", DEFAULT_SECRET_KEY)
DEBUG = os.environ.get("DJANGO_DEBUG", "1" if RUNSERVER else "0") == "1"
# SECURITY: the production server (gunicorn) must never start with the public default key: it would let anyone forge anything
# signed with it. Local commands (manage.py migrate, shell, tests ...) are not blocked.
if SECRET_KEY == DEFAULT_SECRET_KEY and not DEBUG and not TESTING and "gunicorn" in os.path.basename(sys.argv[0]):
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY to a long random value before starting the server.")
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]
if RUNSERVER and DEBUG:
    ALLOWED_HOSTS = ["*"]  # development only: lets a phone on the same Wi-Fi reach http://<computer-ip>:8000
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get("DJANGO_CSRF_ORIGINS", "").split(",") if o]

# MULTI-SCHOOL (django-tenants): every school has its own PostgreSQL schema inside the one database.
#   SHARED_APPS  = tables that live once, in the platform ("public") schema: the list of schools and their web addresses.
#   TENANT_APPS  = tables that every school has for itself (users, classes, exams, results ...).
# accounts, academics, auth ... are in both lists: the platform needs a login for its own owner, and a user points at a class.
SHARED_APPS = [
    "django_tenants",  # must be first
    "schools",
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.admin",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",
    "accounts",
    "academics",
    "controlroom",
]
TENANT_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.admin",
    "rest_framework.authtoken",
    "accounts",
    "academics",
    "controlroom",
    "core",
    "questions",
    "exams",
    "notifications",
    "analytics",
    "gamification",
    "guardians",
    "proctoring",
]
if TESTING:
    # The test suite runs in the platform schema alone, exactly like before: every table exists there.
    SHARED_APPS = SHARED_APPS + [a for a in TENANT_APPS if a not in SHARED_APPS]
INSTALLED_APPS = list(SHARED_APPS) + [a for a in TENANT_APPS if a not in SHARED_APPS]

TENANT_MODEL = "schools.School"
TENANT_DOMAIN_MODEL = "schools.Domain"
DATABASE_ROUTERS = ("django_tenants.routers.TenantSyncRouter",)
# The platform's own address shows only the school list / platform admin / health check. (Tests use the normal address list.)
PUBLIC_SCHEMA_URLCONF = "config.urls" if TESTING else "config.public_urls"
# While old web apps / the paired SMS phone do not yet send a school (X-School header / school-prefixed device token), /api/* without a
# clue goes to this school. Set it to the schema of your first school right after the move, remove it when every web app is rebuilt.
LEGACY_SCHOOL_SCHEMA = os.environ.get("LEGACY_SCHOOL_SCHEMA", "")

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.gzip.GZipMiddleware",  # compresses JSON replies (the monitor, lists, results): roughly 5-10x smaller on the phone; replies under 200 bytes are left alone
    "core.middleware.SecurityHeadersMiddleware",  # nosniff, CSP for the JSON API, permissions policy
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "schools.middleware.SchoolMiddleware",  # picks the school (schema) of this request; after CORS so its 404/403 reach the web app
    "core.middleware.SchoolTimezoneMiddleware",  # the school's own time zone (Settings) for dates and times
    "controlroom.middleware.MaintenanceMiddleware",  # site-wide maintenance switch; after CORS so its 503 reaches the web app
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "controlroom.middleware.OwnerOnlyMiddleware",  # while the site is in maintenance, only the owner may open /django-admin/
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

# PostgreSQL only (one schema per school). Locally (Windows cmd):  set DATABASE_URL=postgres://postgres:YOURPASSWORD@localhost:5432/amani_exams
DATABASES = {
    "default": dj_database_url.config(default="postgres://postgres:postgres@localhost:5432/amani_exams", conn_max_age=60)
}
if "postgresql" not in DATABASES["default"].get("ENGINE", ""):
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured("DATABASE_URL must point to a PostgreSQL database: every school lives in its own PostgreSQL schema.")
DATABASES["default"]["ENGINE"] = "django_tenants.postgresql_backend"

if os.environ.get("REDIS_URL"):
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": os.environ["REDIS_URL"],
            "KEY_FUNCTION": "schools.cache.make_key",  # keys include the school
        }
    }
else:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "KEY_FUNCTION": "schools.cache.make_key"}}

AUTH_USER_MODEL = "accounts.User"

# Login tokens stop working this many hours after the login (the student/teacher simply logs in again).
TOKEN_TTL_HOURS = float(os.environ.get("TOKEN_TTL_HOURS", "12"))
# Starting passwords on the credentials sheet stop working after this many days if never used (an admin issues a new one). 0 = never.
TEMP_PASSWORD_TTL_DAYS = float(os.environ.get("TEMP_PASSWORD_TTL_DAYS", "14"))

# Security headers (SecurityMiddleware sends nosniff and the referrer policy; the clickjacking middleware sends X-Frame-Options).
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# The first hasher is the preferred one. The "initial" hasher is lighter and is used
# only for the starting password (the index number) of bulk-uploaded students, so that
# 500 accounts can be created in under a minute (acceptance test). Django re-hashes with
# the preferred hasher automatically on the first successful login, and the student is
# forced to choose a new password at that point anyway.
PASSWORD_HASHERS = [
    "accounts.hashers.StrongPasswordHasher",  # teachers / admins
    "accounts.hashers.FastPasswordHasher",  # students (accounts/models.py picks it): one salted MD5, no login slowdown
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",  # older hashes still verify and are upgraded
    "accounts.hashers.InitialPasswordHasher",
]

if TESTING:  # tests create many users; the real (slow) hashers would make the suite take minutes
    PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher", "accounts.hashers.FastPasswordHasher", "accounts.hashers.InitialPasswordHasher"]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en"
TIME_ZONE = "Africa/Dar_es_Salaam"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "schools.storage.SchoolFileSystemStorage"},  # one folder per school under MEDIA_ROOT
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MEDIA_URL = "media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))

# Login limits (accounts/throttles.py). Per USER NAME: one account cannot be hammered. Per ADDRESS: generous, because a whole school shares one
# internet address and a class logs in at the same moment. Load testing from ONE computer: set LOGIN_IP_THROTTLE_RATE=100000/min on the test server only.
# The old LOGIN_THROTTLE_RATE name still works as the address limit.
LOGIN_USER_THROTTLE_RATE = os.environ.get("LOGIN_USER_THROTTLE_RATE", "1000/min" if TESTING else "10/min")
ADMIN_LOGIN_USER_LIMIT = int(os.environ.get("ADMIN_LOGIN_USER_LIMIT", "1000" if TESTING else "10"))  # Django admin sign-in tries per user name per 15 minutes
ADMIN_LOGIN_IP_LIMIT = int(os.environ.get("ADMIN_LOGIN_IP_LIMIT", "10000" if TESTING else "30"))  # ... per address per minute (accounts/adminguard.py)
# Starting passwords are derived from this key (accounts/temp_password.py). Empty = use SECRET_KEY. Set it BEFORE the first codes are issued.
TEMP_PASSWORD_KEY = os.environ.get("TEMP_PASSWORD_KEY", "")
LOGIN_IP_THROTTLE_RATE = os.environ.get("LOGIN_IP_THROTTLE_RATE") or os.environ.get("LOGIN_THROTTLE_RATE") or ("100000/min" if TESTING else "6000/min")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "core.pagination.OptionalPagination",  # pages only when ?page= is sent
    "DEFAULT_AUTHENTICATION_CLASSES": ["accounts.authentication.ExpiringTokenAuthentication"],  # tokens die after TOKEN_TTL_HOURS
    # SECURITY: how many reverse proxies sit in front of Django (Render = 1). DRF then takes the client address from the right place
    # in X-Forwarded-For, so the login throttle cannot be dodged by sending a made-up header. 0 = no proxy (local development).
    "NUM_PROXIES": int(os.environ.get("NUM_PROXIES", "0" if (RUNSERVER or TESTING) else "1")),
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
        "accounts.permissions.NotForcedPasswordChange",
    ],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.ScopedRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {},  # the login limits are LOGIN_USER_THROTTLE_RATE / LOGIN_IP_THROTTLE_RATE above (accounts/throttles.py)
    "EXCEPTION_HANDLER": "core.exceptions.friendly_exception_handler",  # crashes become a plain JSON answer; details only in the server log
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    # PDF / Excel / CSV downloads must not be refused because of a browser's Accept header.
    "DEFAULT_CONTENT_NEGOTIATION_CLASS": "core.negotiation.IgnoreAcceptNegotiation",
}

# Web Push (NOT-02). Optional: leave empty and in-app notifications still work.
# Generate keys with:  pip install pywebpush && vapid --gen   (or any VAPID key tool)
# Secret that encrypts parents' names and phone numbers. Not stored in the database. See guardians/crypto.py.
GUARDIAN_KEY = os.environ.get("GUARDIAN_KEY", "")

# Control room (/controlroom/, maintenance mode + God's Eye). Comma-separated user names of the owner(s): only they can get in while the
# site is in maintenance. Empty = any superuser. Optional CONTROLROOM_EXEMPT_PREFIXES = paths that stay up (e.g. ["/api/sms/"] for the SMS phone).
CONTROLROOM_OWNERS = os.environ.get("CONTROLROOM_OWNERS", "")

# Anti-cheat: proximity monitoring during exams (see proctoring/ and the Privacy policy section on location).
PROCTORING_ENABLED = os.environ.get("PROCTORING_ENABLED", "1") == "1"
PROXIMITY_ALERT_METERS = float(os.environ.get("PROXIMITY_ALERT_METERS", "20"))   # alert when two students are closer than this
LOCATION_STALE_SECONDS = int(os.environ.get("LOCATION_STALE_SECONDS", "45"))      # a position older than this is not used
PROXIMITY_CLEAR_SECONDS = int(os.environ.get("PROXIMITY_CLEAR_SECONDS", "60"))    # an alert ends after this long apart
LOCATION_MAX_ACCURACY = float(os.environ.get("LOCATION_MAX_ACCURACY", "100"))     # fixes worse than this (metres) are shown but not compared
# Place names (street, district, country) for administrators. "" switches it off. Point it at your own Nominatim server to keep all data in-house.
GEOCODER_URL = os.environ.get("GEOCODER_URL", "https://nominatim.openstreetmap.org/reverse")
GEOCODER_USER_AGENT = os.environ.get("GEOCODER_USER_AGENT", "AmaniExams/1.0 (school exam system; contact: " + os.environ.get("VAPID_CONTACT_EMAIL", "admin@example.com") + ")")
LEGAL_VERSION = "2026-10-29b"  # bump when the Terms or Privacy policy change; shown to students and stored with each acceptance
VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "")
VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "")
VAPID_CONTACT_EMAIL = os.environ.get("VAPID_CONTACT_EMAIL", "admin@example.com")

# School sign-up (schools/apply.py, schools/provision.py).
#   SCHOOL_BASE_DOMAIN  = e.g. exams.example.com : approved schools may then get <name>.exams.example.com (needs a wildcard DNS record and a wildcard
#                         custom domain on the web host). Empty = the owner types each school's own address when approving.
#   PLATFORM_NOTIFY_EMAIL = who is told about a new application (comma separated). EMAIL_HOST etc. = an SMTP account; without EMAIL_HOST nothing is
#                         sent (mail goes to the server log) and the owner passes the first login to the school from the dashboard.
SCHOOL_BASE_DOMAIN = os.environ.get("SCHOOL_BASE_DOMAIN", "")
PLATFORM_NOTIFY_EMAIL = os.environ.get("PLATFORM_NOTIFY_EMAIL", "")
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend" if EMAIL_HOST else "django.core.mail.backends.console.EmailBackend"
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") != "0"
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", EMAIL_HOST_USER or "no-reply@example.com")

# Production: set CORS_ORIGINS to the address of the web app (https://exams.example.com), nothing else is allowed.
# Every address registered as a school's Domain is allowed too (schools/cors.py), so CORS_ORIGINS can stay empty.
CORS_ALLOWED_ORIGINS = [o for o in os.environ.get("CORS_ORIGINS", "").split(",") if o]
from corsheaders.defaults import default_headers  # noqa: E402
CORS_ALLOW_HEADERS = list(default_headers) + ["x-school"]  # the web app names its school in every request
if RUNSERVER and DEBUG and not CORS_ALLOWED_ORIGINS:
    CORS_ALLOW_ALL_ORIGINS = True  # development only: the web app on localhost:3000, or on a phone via the computer's IP

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # Not during `manage.py test`: the test client speaks plain http and would get 301s.
    SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "1") == "1" and not TESTING
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
