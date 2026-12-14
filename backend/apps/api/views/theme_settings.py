"""Theme settings views (RF-24)."""
import logging
from pathlib import Path

from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.api.serializers.theme_settings import (
    ThemeSettingsReadSerializer,
    ThemeSettingsWriteSerializer,
)
from apps.application.registry import get_repository
from apps.persistence.models import ThemeSettings

logger = logging.getLogger(__name__)

# Logo por defecto del sistema: se sirve siempre que no haya un logo cargado (RF-24).
DEFAULT_LOGO_PATH = Path(__file__).resolve().parents[2] / "infrastructure" / "branding" / "default_logo.svg"


def _get_or_default() -> ThemeSettings:
    """Obtén el singleton o devuelve un default sin guardar en BD."""
    return ThemeSettings.objects.first() or ThemeSettings(id=1)


class ThemeSettingsView(APIView):
    """Admin: GET/PUT /theme-settings (autenticado por default)."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["theme"],
        responses={200: ThemeSettingsReadSerializer},
    )
    def get(self, request):
        """Devuelve la configuración de tema actual."""
        settings_obj = _get_or_default()
        return Response(ThemeSettingsReadSerializer(settings_obj).data)

    @extend_schema(
        tags=["theme"],
        request=ThemeSettingsWriteSerializer,
        responses={200: ThemeSettingsReadSerializer},
    )
    def put(self, request):
        """Actualiza la configuración de tema (upsert singleton)."""
        settings_obj = _get_or_default()
        serializer = ThemeSettingsWriteSerializer(
            settings_obj, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(id=1)  # Asegurar id=1 (singleton)
        return Response(ThemeSettingsReadSerializer(settings_obj).data)


class PublicThemeSettingsView(APIView):
    """Público: GET /public/theme-settings (sin autenticación)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["theme"],
        responses={200: ThemeSettingsReadSerializer},
    )
    def get(self, request):
        """Devuelve color primario + logo_url públicamente (sin logo binario)."""
        settings_obj = _get_or_default()
        return Response(ThemeSettingsReadSerializer(settings_obj).data)


class PublicThemeLogoView(APIView):
    """Público: GET /public/theme-settings/logo (stream del logo singleton)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["theme"],
        responses={200: OpenApiTypes.BINARY},
    )
    def get(self, request):
        """Stream del asset logo del singleton ThemeSettings.

        - 200 con el binario del logo cargado.
        - 200 con el logo por defecto si no hay logo configurado o su archivo falta.
        """
        settings_obj = _get_or_default()
        asset = settings_obj.logo_asset if settings_obj.logo_asset_id else None
        data = None
        if asset is not None:
            try:
                data = get_repository("storage").get(asset.uri)
            except FileNotFoundError:
                logger.warning("El archivo del logo %s no existe en el almacenamiento", asset.id)
        if data is None:
            # Siempre hay logo: sin carga, se sirve el logo por defecto del sistema.
            response = HttpResponse(DEFAULT_LOGO_PATH.read_bytes(), content_type="image/svg+xml")
            response["Cache-Control"] = "no-cache"
            return response

        response = HttpResponse(data, content_type=asset.mime)
        response["Content-Disposition"] = "inline"
        # Sin "immutable": la URL de la página de login no cambia con el logo, así que debe revalidarse.
        response["Cache-Control"] = "no-cache"
        return response
