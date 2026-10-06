"""Client IP resolution (mirrors DRF's BaseThrottle.get_ident)."""
from django.conf import settings


def client_ip(request) -> str:
    """Return the client IP, honoring X-Forwarded-For when behind a proxy."""
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    remote_addr = request.META.get("REMOTE_ADDR", "")
    num_proxies = getattr(settings, "NUM_PROXIES", None)
    if num_proxies is not None:
        if num_proxies == 0 or xff is None:
            return remote_addr
        addrs = xff.split(",")
        return addrs[-min(num_proxies, len(addrs))].strip()
    return "".join(xff.split()) if xff else remote_addr
