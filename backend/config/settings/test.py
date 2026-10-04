"""Settings para la suite de tests.

Usa PostgreSQL real (no SQLite) para poder ejercitar los triggers de
INV-01 e INV-09. pytest-django crea una base `test_<POSTGRES_DB>`.
"""
from .base import *  # noqa: F401,F403

DEBUG = False

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

CELERY_TASK_ALWAYS_EAGER = True

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

STORAGE_BACKEND = "filesystem"
