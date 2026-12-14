"""Aislamiento del backend tras el Worker de Cloudflare (RNF-30).

Con `EDGE_SECRET` definido, el backend solo atiende peticiones que traigan la
cabecera `X-Edge-Secret` correcta (la añade el Worker). Sin él, cualquiera que
conozca la URL del contenedor saltaría el borde y falsearía su IP.
"""
import hmac

from django.conf import settings
from django.http import JsonResponse

from .exception_handler import _TITLES

EDGE_SECRET_HEADER = "HTTP_X_EDGE_SECRET"
HEALTH_PATH = "/api/v1/health"


def edge_secret_matches(request) -> bool:
    """True si hay secreto configurado y la petición lo presenta (tiempo constante)."""
    expected = getattr(settings, "EDGE_SECRET", "") or ""
    if not expected:
        return False
    presented = request.META.get(EDGE_SECRET_HEADER, "")
    return hmac.compare_digest(presented.encode(), expected.encode())


class EdgeSecretMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not getattr(settings, "EDGE_SECRET", ""):
            return self.get_response(request)
        if request.path.rstrip("/") == HEALTH_PATH or edge_secret_matches(request):
            return self.get_response(request)
        return JsonResponse(
            {
                "type": "https://docs.example/errors/edge_forbidden",
                "title": _TITLES[403],
                "status": 403,
                "detail": "Acceso directo no permitido.",
                "code": "edge_forbidden",
            },
            status=403,
            content_type="application/problem+json",
        )
