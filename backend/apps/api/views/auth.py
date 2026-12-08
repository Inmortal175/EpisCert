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
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from apps.api.axes import lockout
from apps.api.serializers.auth import (
    LoginSerializer,
    RefreshSerializer,
    TokenPairSerializer,
    TokenSerializer,
    UserSerializer,
)

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"
ACCESS_MAX_AGE = 15 * 60
REFRESH_MAX_AGE = 7 * 24 * 3600
ACCESS_PATH = "/api"
REFRESH_PATH = "/api/v1/auth"


def _cookie_paths() -> tuple[str, str]:
    """Paths de las cookies bajo el base path público (RNF-23, T-238).

    El navegador llama a `${APP_BASE_PATH}/api/v1/*`; si el path de la cookie
    no lleva el prefijo, no se envía y la sesión no funciona.
    """
    prefix = settings.APP_BASE_PATH
    return prefix + ACCESS_PATH, prefix + REFRESH_PATH


def _set_auth_cookies(response, access: str, refresh: str) -> None:
    secure = settings.AUTH_COOKIE_SECURE
    access_path, refresh_path = _cookie_paths()
    response.set_cookie(
        ACCESS_COOKIE, access, max_age=ACCESS_MAX_AGE, httponly=True,
        secure=secure, samesite="Strict", path=access_path,
    )
    response.set_cookie(
        REFRESH_COOKIE, refresh, max_age=REFRESH_MAX_AGE, httponly=True,
        secure=secure, samesite="Strict", path=refresh_path,
    )


def _clear_auth_cookies(response) -> None:
    access_path, refresh_path = _cookie_paths()
    response.delete_cookie(ACCESS_COOKIE, path=access_path)
    response.delete_cookie(REFRESH_COOKIE, path=refresh_path)


class LoginView(APIView):
    permission_classes = [AllowAny]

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
        refresh = RefreshToken.for_user(user)
        access = str(refresh.access_token)
        response = Response(
            {"access": access, "refresh": str(refresh)}, status=status.HTTP_200_OK
        )
        _set_auth_cookies(response, access, str(refresh))
        return response


class RefreshView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=RefreshSerializer, responses=TokenSerializer)
    def post(self, request):
        raw = request.data.get("refresh") or request.COOKIES.get(REFRESH_COOKIE)
        serializer = TokenRefreshSerializer(data={"refresh": raw})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        access = data["access"]
        refresh = data.get("refresh", raw)
        body = {"access": access}
        if data.get("refresh"):
            body["refresh"] = data["refresh"]
        response = Response(body, status=status.HTTP_200_OK)
        _set_auth_cookies(response, access, refresh)
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        raw = request.data.get("refresh") or request.COOKIES.get(REFRESH_COOKIE)
        if raw:
            try:
                RefreshToken(raw).blacklist()
            except TokenError:
                pass
        response = Response(status=status.HTTP_204_NO_CONTENT)
        _clear_auth_cookies(response)
        return response


class MeView(APIView):
    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)
