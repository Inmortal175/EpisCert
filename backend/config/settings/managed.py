"""Base de datos y caché según el entorno (RNF-14, T-289).

Funciones puras sobre un mapa de variables: sin ellas el comportamiento es el
de siempre (PostgreSQL directo y Redis). Ver `docs/deploy/cloudflare.md`.
"""
from collections.abc import Mapping
from typing import Any

from django.core.exceptions import ImproperlyConfigured

# DatabaseCache trae 300 entradas por defecto: descartaría límites de tasa y
# bloqueos de emisión con tráfico normal.
DATABASE_CACHE_MAX_ENTRIES = 100_000
_TRUE = {"1", "true", "yes", "on"}
_SSL_VARIABLES = {"sslmode": "POSTGRES_SSLMODE", "sslrootcert": "POSTGRES_SSLROOTCERT"}


def database_settings(environ: Mapping[str, str]) -> dict[str, Any]:
    if gateway_url := environ.get("D1_GATEWAY_URL"):
        # Cloudflare D1 (RNF-47, ADR-029); el esquema no se migra desde la aplicación.
        return {
            "ENGINE": "apps.persistence.d1",
            "NAME": "d1",
            "OPTIONS": {"gateway_url": gateway_url},
        }
    pooled = environ.get("DB_POOLED", "").lower() in _TRUE
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": environ.get("POSTGRES_DB", "cert_dev"),
        "USER": environ.get("POSTGRES_USER", "cert_app"),
        "PASSWORD": environ.get("POSTGRES_PASSWORD", "dev"),
        "HOST": environ.get("POSTGRES_HOST", "postgres"),
        "PORT": environ.get("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": 60,
        # Un pooler en modo transacción no conserva cursores entre sentencias.
        "DISABLE_SERVER_SIDE_CURSORS": pooled,
        "OPTIONS": {
            option: environ[name]
            for option, name in _SSL_VARIABLES.items()
            if environ.get(name)
        },
    }


def cache_settings(environ: Mapping[str, str]) -> dict[str, Any]:
    backend = environ.get("CACHE_BACKEND") or "redis"
    if backend == "redis":
        return {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": environ.get("REDIS_URL", "redis://redis:6379/0"),
        }
    if backend == "database":
        return {
            "BACKEND": "django.core.cache.backends.db.DatabaseCache",
            "LOCATION": "django_cache",
            "OPTIONS": {"MAX_ENTRIES": DATABASE_CACHE_MAX_ENTRIES},
        }
    raise ImproperlyConfigured(f"CACHE_BACKEND debe ser 'redis' o 'database', no '{backend}'.")


_CLOUDFLARE_QUEUE_VARIABLES = (
    "CF_ACCOUNT_ID",
    "CF_QUEUE_ID",
    "CF_QUEUES_API_TOKEN",
    "QUEUE_SECRET",
)
MIN_SECRET_LENGTH = 32


def issuance_queue_settings(environ: Mapping[str, str]) -> dict[str, str]:
    """Cola de emisión (RN-09.18, ADR-028): `celery` o `cloudflare`."""
    backend = environ.get("ISSUANCE_QUEUE") or "celery"
    if backend not in ("celery", "cloudflare"):
        raise ImproperlyConfigured(
            f"ISSUANCE_QUEUE debe ser 'celery' o 'cloudflare', no '{backend}'."
        )
    cloudflare = backend == "cloudflare"
    values = {
        name: (environ.get(name, "") if cloudflare else "")
        for name in _CLOUDFLARE_QUEUE_VARIABLES
    }
    if cloudflare:
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise ImproperlyConfigured(
                "Variables obligatorias con ISSUANCE_QUEUE=cloudflare: " + ", ".join(missing)
            )
        if len(values["QUEUE_SECRET"]) < MIN_SECRET_LENGTH:
            raise ImproperlyConfigured(
                f"QUEUE_SECRET debe tener al menos {MIN_SECRET_LENGTH} caracteres."
            )
    return {"ISSUANCE_QUEUE": backend, **values}
