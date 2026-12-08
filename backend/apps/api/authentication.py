"""Authentication from httpOnly cookies (ADR-009)."""
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken

from apps.api.tokens import is_revoked

ACCESS_COOKIE = "access_token"


class CookieJWTAuthentication(JWTAuthentication):
    """Read the access token from the `access_token` cookie (fallback: header)."""

    def get_header(self, request):
        token = request.COOKIES.get(ACCESS_COOKIE)
        if token:
            return f"Bearer {token}".encode()
        return super().get_header(request)

    def get_validated_token(self, raw_token):
        token = super().get_validated_token(raw_token)
        if is_revoked(token):
            raise InvalidToken("La sesión ya no es válida.")
        return token
