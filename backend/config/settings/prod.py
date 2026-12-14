"""Settings de producción (endurecidos)."""
import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403
from .base import env_list

# Sin valores por defecto: base.py cae a claves de desarrollo si faltan, y eso
# no debe llegar a producción. El proceso no arranca si falta cualquiera.
_REQUIRED_SECRETS = ("SECRET_KEY", "JWT_SIGNING_KEY", "DJANGO_FERNET_KEY")
_missing_secrets = [name for name in _REQUIRED_SECRETS if not os.environ.get(name)]
if _missing_secrets:
    raise ImproperlyConfigured(
        "Variables obligatorias en producción no definidas: " + ", ".join(_missing_secrets)
    )

_edge_secret = os.environ.get("EDGE_SECRET", "")
if _edge_secret and len(_edge_secret) < 32:
    raise ImproperlyConfigured("EDGE_SECRET debe tener al menos 32 caracteres.")

DEBUG = False

AUTH_COOKIE_SECURE = True

SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# El proxy same-origin de Next.js reenvía el host real (ADR-017, RNF-30).
USE_X_FORWARDED_HOST = True
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "")
SECURE_HSTS_SECONDS = 15_552_000  # 6 meses
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "no-referrer"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
X_FRAME_OPTIONS = "DENY"
