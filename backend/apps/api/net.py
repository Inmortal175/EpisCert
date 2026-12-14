"""Client IP resolution (mirrors DRF's BaseThrottle.get_ident)."""
import ipaddress

from django.conf import settings


def _edge_ip(request) -> str | None:
    """IP real que el Worker declara, solo si la petición porta el secreto de borde."""
    from apps.api.edge import edge_secret_matches

    if not edge_secret_matches(request):
        return None
    candidate = request.META.get("HTTP_X_CLIENT_IP", "").strip()
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


def client_ip(request) -> str:
    """Return the client IP, honoring the trusted edge, then X-Forwarded-For."""
    edge = _edge_ip(request)
    if edge:
        return edge
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    remote_addr = request.META.get("REMOTE_ADDR", "")
    num_proxies = getattr(settings, "NUM_PROXIES", None)
    if num_proxies is not None:
        if num_proxies == 0 or xff is None:
            return remote_addr
        addrs = xff.split(",")
        return addrs[-min(num_proxies, len(addrs))].strip()
    return "".join(xff.split()) if xff else remote_addr


def axes_client_ip(request) -> str:
    """Resolver de django-axes: el mismo que usan los límites de tasa."""
    return client_ip(request)
