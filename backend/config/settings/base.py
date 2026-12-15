"""Settings base — compartidos por todos los entornos."""
import os
from datetime import timedelta
from pathlib import Path

from .managed import cache_settings, database_settings, issuance_queue_settings

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name, default)


def env_bool(name: str, default: bool = False) -> bool:
    return str(env(name, default)).lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    raw = env(name, default) or ""
    return [item.strip() for item in raw.split(",") if item.strip()]


SECRET_KEY = env("SECRET_KEY", "insecure-dev-key")
DEBUG = env_bool("DEBUG", False)
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
# Número de proxies de confianza que añaden IP a X-Forwarded-For (ver apps/api/net.py).
# 0 = no confiar en XFF (por defecto, seguro). Producción lo define explícitamente.
NUM_PROXIES = int(env("NUM_PROXIES", "0"))
# Secreto compartido con el Worker de Cloudflare (apps/api/edge.py). Si está
# definido, el backend rechaza lo que no lo traiga y confía en `X-Client-IP`.
EDGE_SECRET = env("EDGE_SECRET", "") or ""

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "corsheaders",
    "axes",
    "apps.persistence",
    "apps.api",
    "apps.infrastructure",
]

MIDDLEWARE = [
    "apps.api.edge.EdgeSecretMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {"default": database_settings(os.environ)}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-pe"
TIME_ZONE = "America/Lima"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = env("MEDIA_ROOT", str(BASE_DIR / "media"))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CACHES = {"default": cache_settings(os.environ)}

# Caché de verificación pública (RN-11.11, ADR-026). Red de seguridad: la
# invalidación real ocurre por cambios del administrador.
VERIFICATION_CACHE_TTL = int(env("VERIFICATION_CACHE_TTL", "3600"))
# Resultados negativos (DNI o token inexistente): TTL corto para acotar memoria
# ante enumeración.
VERIFICATION_CACHE_NEGATIVE_TTL = int(env("VERIFICATION_CACHE_NEGATIVE_TTL", "300"))
# Duración mínima de las respuestas públicas (RN-11.5). 0 desactiva. Ocupa un
# worker de gunicorn durante la espera.
PUBLIC_MIN_RESPONSE_MS = int(env("PUBLIC_MIN_RESPONSE_MS", "100"))

CELERY_BROKER_URL = env("CELERY_BROKER_URL", "redis://redis:6379/1")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", "redis://redis:6379/2")
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", False)

# Emisión asíncrona (RN-09.12, ADR-026).
# Lotes con más filas pendientes que este umbral se emiten en segundo plano.
ISSUANCE_ASYNC_THRESHOLD = int(env("ISSUANCE_ASYNC_THRESHOLD", "100"))
# Cola de emisión (RN-09.18..RN-09.21, ADR-028). Con Cloudflare Queues cada mensaje
# emite un trozo del lote y el bloqueo dura poco para poder reintentar.
_queue = issuance_queue_settings(os.environ)
ISSUANCE_QUEUE = _queue["ISSUANCE_QUEUE"]
CF_ACCOUNT_ID = _queue["CF_ACCOUNT_ID"]
CF_QUEUE_ID = _queue["CF_QUEUE_ID"]
CF_QUEUES_API_TOKEN = _queue["CF_QUEUES_API_TOKEN"]
QUEUE_SECRET = _queue["QUEUE_SECRET"]
ISSUANCE_CHUNK_SIZE = int(env("ISSUANCE_CHUNK_SIZE", "25"))
ISSUANCE_CHUNK_LOCK_SECONDS = int(env("ISSUANCE_CHUNK_LOCK_SECONDS", "900"))
# Duración máxima esperada de un lote: TTL del bloqueo por promoción y
# `visibility_timeout` del broker (debe superarla, o Redis reentrega la tarea
# mientras sigue corriendo).
ISSUANCE_TASK_MAX_SECONDS = int(env("ISSUANCE_TASK_MAX_SECONDS", "43200"))
CELERY_BROKER_TRANSPORT_OPTIONS = {
    "visibility_timeout": ISSUANCE_TASK_MAX_SECONDS,
}

# Public verification rate limits (RF-20, ADR-011).
RATE_LIMIT_VERIFY_PER_IP = env("RATE_LIMIT_VERIFY_PER_IP", "60/min")
RATE_LIMIT_VERIFY_PER_DNI = env("RATE_LIMIT_VERIFY_PER_DNI", "10/min")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "apps.api.authentication.CookieJWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_PAGINATION_CLASS": "apps.api.pagination.StandardPagination",
    "PAGE_SIZE": 10,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.api.exception_handler.problem_json_exception_handler",
    "DEFAULT_THROTTLE_RATES": {
        "public_ip": RATE_LIMIT_VERIFY_PER_IP,
        "public_dni": RATE_LIMIT_VERIFY_PER_DNI,
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    # Duración máxima de la sesión desde el login; rotar no la extiende.
    "REFRESH_TOKEN_LIFETIME": timedelta(hours=12),
    # Cambiar la contraseña invalida los tokens ya emitidos.
    "CHECK_REVOKE_TOKEN": True,
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": env("JWT_SIGNING_KEY", SECRET_KEY),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "sub",
    "JTI_CLAIM": "jti",
    "TOKEN_TYPE_CLAIM": "token_type",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Certificate Generation API",
    "DESCRIPTION": "API del Sistema de Generación de Certificados.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:3000")
CORS_ALLOW_CREDENTIALS = True

AUTH_COOKIE_SECURE = env_bool("AUTH_COOKIE_SECURE", False)
# Base path público de la app (p. ej. `/cert`); vacío = raíz. Prefija el path de
# las cookies de auth (RNF-23, T-238). Mismo valor que usa el build del frontend.
APP_BASE_PATH = (env("APP_BASE_PATH", "") or "").rstrip("/")

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

AXES_ENABLED = env_bool("AXES_ENABLED", True)
AXES_FAILURE_LIMIT = int(env("AXES_FAILURE_LIMIT", "5"))
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = ["ip_address", "username"]
AXES_RESET_ON_SUCCESS = True
AXES_CLIENT_IP_CALLABLE = "apps.api.net.axes_client_ip"
AXES_LOCKOUT_CALLABLE = "apps.api.axes.lockout"
AXES_HANDLER = "axes.handlers.database.AxesDatabaseHandler"

STORAGE_BACKEND = env("STORAGE_BACKEND", "filesystem")
STORAGE_ROOT = env("STORAGE_ROOT", str(BASE_DIR / "media"))
# Origen público del FRONTEND donde vive `/verify/{token}`. El QR del
# certificado y los enlaces de email apuntan a `{PUBLIC_BASE_URL}/verify/{token}`.
PUBLIC_BASE_URL = env("PUBLIC_BASE_URL", "http://localhost:3000")

# Cifrado de credenciales SMTP (ADR-021). En prod: lista `DJANGO_FERNET_KEYS`
# (claves separadas por coma); la primera cifra, todas descifran.
DEV_DEFAULT_FERNET_KEY = "30WNUZC2zJQJVtxZZs8hEZHRcZ1UZj_8AqSmn76yQ0M="
FERNET_KEYS = env_list(
    "DJANGO_FERNET_KEYS",
    env("DJANGO_FERNET_KEY", DEV_DEFAULT_FERNET_KEY),
)

# Rate limiting de envíos por email (RNF-39).
EMAIL_RATE_LIMIT_PER_MIN = int(env("EMAIL_RATE_LIMIT_PER_MIN", "30"))
EMAIL_RATE_LIMIT_PER_DAY = int(env("EMAIL_RATE_LIMIT_PER_DAY", "500"))
EMAIL_TIMEOUT = int(env("EMAIL_TIMEOUT", "30"))

# Email (MailHog en desarrollo)
EMAIL_HOST = env("EMAIL_HOST", "mailhog")
EMAIL_PORT = int(env("EMAIL_PORT", "1025"))
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

# Firma con DNIe (RF-26, ADR-027). Las raíces de confianza (INDECOPI/RENIEC) y las CRL se leen
# de estos directorios al validar cada firma; no hay credenciales ni servicios de terceros.
SIGNING_TRUST_ROOTS_DIR = env("SIGNING_TRUST_ROOTS_DIR", str(BASE_DIR / "trust" / "roots"))
SIGNING_CRL_DIR = env("SIGNING_CRL_DIR", str(BASE_DIR / "trust" / "crl"))
# TSL oficial de INDECOPI (RN-26.24). Se activa solo si `SIGNING_TSL_SIGNER_CERT` apunta al
# certificado (DER o PEM) con el que se firma la lista: ese anclaje lo entrega el administrador
# por un canal confiable. Con la TSL activa, manda sobre `SIGNING_TRUST_ROOTS_DIR`.
SIGNING_TSL_URL = env("SIGNING_TSL_URL", "")
SIGNING_TSL_PATH = env("SIGNING_TSL_PATH", str(BASE_DIR / "trust" / "tsl.xml"))
SIGNING_TSL_SIGNER_CERT = env("SIGNING_TSL_SIGNER_CERT", "")
# URL de CRL a mantener en `SIGNING_CRL_DIR`, separadas por comas (`manage.py refresh_trust`).
SIGNING_CRL_URLS = env("SIGNING_CRL_URLS", "")
# Reintentos de la consulta de revocación por red cuando queda desconocida.
SIGNING_REVOCATION_ATTEMPTS = int(env("SIGNING_REVOCATION_ATTEMPTS", "3"))
# Consulta la revocación por red (OCSP/CRL del certificado). Desactivado por defecto: en un
# entorno sin salida a RENIEC la revocación queda como desconocida y se rechaza (RN-26.6).
SIGNING_FETCH_REVOCATION = env_bool("SIGNING_FETCH_REVOCATION", False)
# Tolerancia explícita y auditada a la revocación desconocida (RN-26.6). Solo para contingencias.
SIGNING_TOLERATE_UNKNOWN_REVOCATION = env_bool("SIGNING_TOLERATE_UNKNOWN_REVOCATION", False)

# Almacenamiento S3 compatible (Cloudflare R2, AWS S3, MinIO) cuando STORAGE_BACKEND=s3.
# Para R2: S3_ENDPOINT_URL=https://<id-de-cuenta>.r2.cloudflarestorage.com y S3_REGION=auto.
S3_BUCKET = env("S3_BUCKET", "")
S3_ENDPOINT_URL = env("S3_ENDPOINT_URL", "")
S3_ACCESS_KEY_ID = env("S3_ACCESS_KEY_ID", "")
S3_SECRET_ACCESS_KEY = env("S3_SECRET_ACCESS_KEY", "")
S3_REGION = env("S3_REGION", "auto")
