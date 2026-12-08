"""Redis-backed verification cache (RN-11.11..RN-11.14, RN-12.7, ADR-026).

Keys are `verif:{generation}:{kind}:{HMAC-SHA256(derived_key, value)}`: the DNI
or token never appears in clear in the key. The generation is a random value,
replaced on every invalidation: if it is lost (Redis restart, eviction), a new
random one is created and old entries are never read again. The generation is
read once, before loading from PostgreSQL, and the result is stored under it.
Backend errors are logged and treated as a miss (fail-open for reads).
"""
import hashlib
import hmac
import logging
import secrets
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)

GENERATION_KEY = "verif:gen"
INVALIDATION_ATTEMPTS = 3
_MISS = object()


def _new_generation() -> str:
    return secrets.token_hex(8)


class RedisVerificationCache:
    def __init__(
        self,
        secret: str | None = None,
        ttl: int | None = None,
        negative_ttl: int | None = None,
        backend: Any | None = None,
    ) -> None:
        from django.conf import settings

        base_secret = secret or settings.SECRET_KEY
        # Clave derivada: no se usa SECRET_KEY directamente para el HMAC.
        self._key_secret = hashlib.sha256(
            f"verification-cache:{base_secret}".encode()
        ).digest()
        self._ttl = ttl if ttl is not None else settings.VERIFICATION_CACHE_TTL
        self._negative_ttl = (
            negative_ttl
            if negative_ttl is not None
            else settings.VERIFICATION_CACHE_NEGATIVE_TTL
        )
        if backend is None:
            from django.core.cache import cache

            backend = cache
        self._backend = backend

    def get_or_load(
        self,
        kind: str,
        value: str,
        loader: Callable[[], Any],
        is_negative: Callable[[Any], bool] | None = None,
    ) -> Any:
        try:
            key = self._key(self._generation(), kind, value)
            cached = self._backend.get(key, _MISS)
        except Exception as exc:  # noqa: BLE001 - fail-open (RN-11.14)
            logger.warning("verification cache read failed: %s", exc)
            return loader()

        if cached is not _MISS:
            return cached

        payload = loader()
        timeout = self._negative_ttl if is_negative and is_negative(payload) else self._ttl
        try:
            self._backend.set(key, payload, timeout)
        except Exception as exc:  # noqa: BLE001 - fail-open (RN-11.14)
            logger.warning("verification cache write failed: %s", exc)
        return payload

    def invalidate_all(self) -> None:
        last_error: Exception | None = None
        for _ in range(INVALIDATION_ATTEMPTS):
            try:
                self._backend.set(GENERATION_KEY, _new_generation(), None)
                return
            except Exception as exc:  # noqa: BLE001 - retried, then logged as ERROR
                logger.warning("verification cache invalidation failed: %s", exc)
                last_error = exc
        logger.error(
            "verification cache invalidation gave up after %d attempts: %s",
            INVALIDATION_ATTEMPTS,
            last_error,
        )

    def _generation(self) -> str:
        generation = self._backend.get(GENERATION_KEY)
        if generation is None:
            self._backend.add(GENERATION_KEY, _new_generation(), None)
            generation = self._backend.get(GENERATION_KEY)
        return str(generation)

    def _key(self, generation: str, kind: str, value: str) -> str:
        digest = hmac.new(self._key_secret, value.encode(), hashlib.sha256).hexdigest()
        return f"verif:{generation}:{kind}:{digest}"
