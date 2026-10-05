"""django-axes lockout response in RFC 7807 format (RNF-30)."""
from django.http import JsonResponse

from .exception_handler import _TITLES


def lockout(request, credentials, *args, **kwargs):
    return JsonResponse(
        {
            "type": "https://docs.example/errors/account_locked",
            "title": _TITLES[403],
            "status": 403,
            "detail": "Demasiados intentos fallidos. Intente más tarde.",
            "code": "account_locked",
        },
        status=403,
        content_type="application/problem+json",
    )
