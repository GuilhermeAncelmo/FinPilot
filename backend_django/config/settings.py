import os

from django.core.exceptions import ImproperlyConfigured

from .database import database_settings


def required_env(name: str) -> str:
    value = os.environ.get(name)
    if not value or not value.strip():
        raise ImproperlyConfigured(f"Configure a variável de ambiente {name}.")
    return value


ENVIRONMENT = os.environ.get("FINPILOT_ENV", "production")
if ENVIRONMENT not in {"development", "production"}:
    raise ImproperlyConfigured("FINPILOT_ENV deve ser development ou production.")

DEBUG = ENVIRONMENT == "development"
SECRET_KEY = required_env("DJANGO_SECRET_KEY")
if not DEBUG and (len(SECRET_KEY) < 50 or SECRET_KEY.startswith("django-insecure-")):
    raise ImproperlyConfigured("Configure DJANGO_SECRET_KEY para uso em produção.")

if DEBUG:
    ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
else:
    ALLOWED_HOSTS = [
        host.strip()
        for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
        if host.strip()
    ]
    if os.environ.get("VERCEL") == "1":
        ALLOWED_HOSTS.extend(
            host for host in (
                os.environ.get("VERCEL_URL"),
                os.environ.get("VERCEL_BRANCH_URL"),
                os.environ.get("VERCEL_PROJECT_PRODUCTION_URL"),
            ) if host
        )
    if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
        raise ImproperlyConfigured("Configure nomes de host explícitos para produção.")

SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
if os.environ.get("NEON_AUTH_BASE_URL"):
    SESSION_COOKIE_AGE = 15 * 60
CSRF_COOKIE_SECURE = not DEBUG
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "0")) if not DEBUG else 0
if not DEBUG and (os.environ.get("DJANGO_TRUST_HTTPS_PROXY") == "1" or os.environ.get("VERCEL") == "1"):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

INSTALLED_APPS = [
    "config",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [os.path.join(os.path.dirname(__file__), "templates")],
    "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
}]
CSRF_FAILURE_VIEW = "config.session_views.csrf_failure"
WSGI_APPLICATION = "config.wsgi.application"

if not os.environ.get("DATABASE_URL"):
    required_env("POSTGRES_PASSWORD")
    required_env("POSTGRES_HOST")
try:
    DATABASES = {"default": database_settings()}
except ValueError as exc:
    raise ImproperlyConfigured(str(exc)) from exc

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_THROTTLE_RATES": {"login": "10/min"},
    "NUM_PROXIES": 0,
}
