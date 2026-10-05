"""Authentication from httpOnly cookies (ADR-009)."""
from rest_framework_simplejwt.authentication import JWTAuthentication

ACCESS_COOKIE = "access_token"


class CookieJWTAuthentication(JWTAuthentication):
    """Read the access token from the `access_token` cookie (fallback: header)."""

    def get_header(self, request):
        token = request.COOKIES.get(ACCESS_COOKIE)
        if token:
            return f"Bearer {token}".encode()
        return super().get_header(request)
