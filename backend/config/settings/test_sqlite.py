"""Suite sobre SQLite, el motor de Cloudflare D1 (RNF-47, ADR-029).

SQLite local no reproduce todos los límites de D1 (ver ADR-029).
"""
from .test import *  # noqa: F401,F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
