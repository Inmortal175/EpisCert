"""Rate limiting for public endpoints (RF-20, RNF-08, ADR-011).

Two independent scopes: per IP (all public endpoints) and per DNI
(`/public/verify`). `RateLimitHeadersMixin` exposes the throttle budget
through standard `X-RateLimit-*` headers.
"""
import math
from typing import Any

from django.utils.crypto import salted_hmac
from rest_framework.throttling import SimpleRateThrottle

from apps.api.net import client_ip


class PublicIPThrottle(SimpleRateThrottle):
    scope = "public_ip"

    def get_ident(self, request) -> str:
        return client_ip(request)

    def get_cache_key(self, request, view) -> str:
        return f"throttle:public_ip:{self.get_ident(request)}"


class PublicDniThrottle(SimpleRateThrottle):
    scope = "public_dni"

    def get_cache_key(self, request, view) -> str | None:
        dni = request.query_params.get("dni")
        if not dni:
            return None
        digest = salted_hmac("public-dni-throttle", dni, algorithm="sha256")
        return f"throttle:public_dni:{digest.hexdigest()}"


class RateLimitHeadersMixin:
    """Add `X-RateLimit-*` headers derived from the active throttles."""

    def check_throttles(self, request) -> None:
        self._throttles_in_play = list(self.get_throttles())
        durations = []
        for throttle in self._throttles_in_play:
            if not throttle.allow_request(request, self):
                durations.append(throttle.wait())
        if durations:
            self.throttled(request, max(durations))

    def finalize_response(self, request, response, *args: Any, **kwargs: Any):
        response = super().finalize_response(request, response, *args, **kwargs)
        for header, value in self._rate_limit_headers().items():
            response[header] = value
        return response

    def _rate_limit_headers(self) -> dict[str, str]:
        candidates = []
        for throttle in getattr(self, "_throttles_in_play", []):
            if getattr(throttle, "key", None) is None:
                continue
            num_requests = getattr(throttle, "num_requests", None)
            history = getattr(throttle, "history", None)
            now = getattr(throttle, "now", None)
            duration = getattr(throttle, "duration", None)
            if num_requests is None or history is None or now is None:
                continue
            remaining = max(num_requests - len(history), 0)
            reset = self._reset_seconds(history, now, duration or 0)
            candidates.append((remaining, num_requests, reset))
        if not candidates:
            return {}
        remaining, num_requests, reset = min(candidates, key=lambda item: item[0])
        return {
            "X-RateLimit-Limit": str(num_requests),
            "X-RateLimit-Remaining": str(remaining),
            "X-RateLimit-Reset": str(reset),
        }

    @staticmethod
    def _reset_seconds(history: list[float], now: float, duration: float) -> int:
        oldest = min(history) if history else now
        return int(math.ceil(oldest + duration - now))
