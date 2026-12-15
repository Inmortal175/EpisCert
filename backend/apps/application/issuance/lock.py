"""Una sola ejecución de emisión por promoción (RN-09.16, RN-09.21).

Recibe la caché como parámetro: la capa de aplicación no conoce a Django. La
corrección la garantiza el bloqueo de fila; esto solo evita trabajo repetido.
"""
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

LOCK_PREFIX = "issuance-lock:"


@contextmanager
def issuance_lock(cache: Any, enrollment_id: Any, ttl: int) -> Iterator[bool]:
    key = f"{LOCK_PREFIX}{enrollment_id}"
    token = uuid.uuid4().hex
    acquired = cache.add(key, token, ttl)
    try:
        yield acquired
    finally:
        if acquired and cache.get(key) == token:
            cache.delete(key)
