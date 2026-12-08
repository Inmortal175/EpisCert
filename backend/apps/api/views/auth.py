"""Auth views: login, refresh, logout, me (ADR-009/010)."""
from django.conf import settings
from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import aware_utcnow, datetime_to_epoch

from apps.api.authentication import CookieJWTAuthentication
from apps.api.axes import lockout
from apps.api.serializers.auth import (
    LoginSerializer,
    RefreshSerializer,
    TokenPairSerializer,
    TokenSerializer,
    UserSerializer,
)
from apps.api.tokens import (
    access_for,
    decode,
    is_revoked,
    revoke_all_sessions,
    revoke_session,
    start_session,
)
from apps.application.registry import get_repository

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"
ACCESS_PATH = "/api"
REFRESH_PATH = "/api/v1/auth"


def _cookie_paths() -> tuple[str, str]:
    """Paths de las cookies bajo el base path público (RNF-23, T-238).

    El navegador llama a `${APP_BASE_PATH}/api/v1/*`; si el path de la cookie
    no lleva el prefijo, no se envía y la sesión no funciona.
    """
    prefix = settings.APP_BASE_PATH
    return prefix + ACCESS_PATH, prefix + REFRESH_PATH


def _set_auth_cookies(response, access: str, refresh: RefreshToken) -> None:
    secure = settings.AUTH_COOKIE_SECURE
    access_path, refresh_path = _cookie_paths()
    response.set_cookie(
        ACCESS_COOKIE, access,
        max_age=int(api_settings.ACCESS_TOKEN_LIFETIME.total_seconds()), httponly=True,
        secure=secure, samesite="Strict", path=access_path,
    )
    response.set_cookie(
        REFRESH_COOKIE, str(refresh),
        max_age=refresh["exp"] - datetime_to_epoch(aware_utcnow()), httponly=True,
        secure=secure, samesite="Strict", path=refresh_path,
    )


def _clear_auth_cookies(response) -> None:
    access_path, refresh_path = _cookie_paths()
    response.delete_cookie(ACCESS_COOKIE, path=access_path)
    response.delete_cookie(REFRESH_COOKIE, path=refresh_path)


class _SessionEndpoint(APIView):
    """Login, refresh y logout no dependen del access que traiga el navegador."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    def get_authenticate_header(self, request) -> str:
        return 'Bearer realm="api"'  # mantiene 401 en lugar de 403


class LoginView(_SessionEndpoint):
    @extend_schema(request=LoginSerializer, responses=TokenPairSerializer)
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        credentials = {"username": serializer.validated_data["username"]}
        user = authenticate(
            request._request,
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        if getattr(request._request, "axes_locked_out", False):
            return lockout(request._request, credentials)
        if user is None:
            raise AuthenticationFailed("Credenciales inválidas.")
        refresh = start_session(user)
        access = str(access_for(refresh))
        response = Response(
            {"access": access, "refresh": str(refresh)}, status=status.HTTP_200_OK
        )
        _set_auth_cookies(response, access, refresh)
        return response


class RefreshView(_SessionEndpoint):
    @extend_schema(request=RefreshSerializer, responses=TokenSerializer)
    def post(self, request):
        raw = request.data.get("refresh") or request.COOKIES.get(REFRESH_COOKIE)
        refresh = _rotate(raw)
        access = str(access_for(refresh))
        response = Response(
            {"access": access, "refresh": str(refresh)}, status=status.HTTP_200_OK
        )
        _set_auth_cookies(response, access, refresh)
        return response


def _rotate(raw: str | None) -> RefreshToken:
    """Cambia un refresh vigente por otro con el mismo fin de sesión."""
    claims = decode(raw)
    if claims is None or is_revoked(claims):
        raise AuthenticationFailed("La sesión ya no es válida.")
    try:
        refresh = RefreshToken(raw)
    except TokenError as exc:
        # Firma y vigencia correctas pero ya usado: se asume robo (RN-19.4).
        user_id = claims[api_settings.USER_ID_CLAIM]
        revoke_all_sessions(user_id)
        get_repository("audit_log").create(
            action="refresh_reuse_detected",
            entity_type="session",
            entity_id=None,
            metadata={"user_id": str(user_id)},
        )
        raise AuthenticationFailed("La sesión ya no es válida.") from exc

    CookieJWTAuthentication().get_user(refresh)  # usuario activo y misma contraseña
    refresh.blacklist()
    refresh.set_jti()
    refresh.set_iat()
    refresh.outstand()
    return refresh


class LogoutView(_SessionEndpoint):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        raw = request.data.get("refresh") or request.COOKIES.get(REFRESH_COOKIE)
        for token in (raw, request.COOKIES.get(ACCESS_COOKIE)):
            revoke_session(decode(token))
        if raw:
            try:
                RefreshToken(raw).blacklist()
            except TokenError:
                pass  # ya estaba invalidado
        response = Response(status=status.HTTP_204_NO_CONTENT)
        _clear_auth_cookies(response)
        return response


class MeView(APIView):
    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)
