"""Settings para la suite de tests.

Usa PostgreSQL real (no SQLite) para poder ejercitar los triggers de
INV-01 e INV-09. pytest-django crea una base `test_<POSTGRES_DB>`.
"""
from cryptography.fernet import Fernet

from .base import *  # noqa: F401,F403

DEBUG = False

FERNET_KEYS = [Fernet.generate_key().decode()]

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

CELERY_TASK_ALWAYS_EAGER = True

# Sin esperas en tests; el comportamiento se prueba con un reloj simulado.
PUBLIC_MIN_RESPONSE_MS = 0

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

STORAGE_BACKEND = "filesystem"

# In-memory cache: fast, isolated throttling per test process.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "cert-test-cache",
    }
}

# Low rates so the suite can exercise 429 without many requests.
RATE_LIMIT_VERIFY_PER_IP = "3/min"
RATE_LIMIT_VERIFY_PER_DNI = "2/min"
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {  # noqa: F405
    "public_ip": RATE_LIMIT_VERIFY_PER_IP,
    "public_dni": RATE_LIMIT_VERIFY_PER_DNI,
}
