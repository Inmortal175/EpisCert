"""Tiempo mínimo de respuesta en endpoints públicos (RN-11.5, RN-12.5)."""
import time
from typing import Any

from django.conf import settings

# Solo las respuestas que revelarían si el dato existe. Los 400 y 429 no se
# retrasan para no ocupar workers durante un abuso.
PADDED_STATUSES = frozenset({200, 304, 404, 410})


class MinimumResponseTimeMixin:
    """Iguala la duración de aciertos y fallos hasta un mínimo configurable."""

    def dispatch(self, request, *args: Any, **kwargs: Any):
        started = time.monotonic()
        response = super().dispatch(request, *args, **kwargs)
        minimum = settings.PUBLIC_MIN_RESPONSE_MS / 1000
        remaining = minimum - (time.monotonic() - started)
        if remaining > 0 and response.status_code in PADDED_STATUSES:
            time.sleep(remaining)
        return response
