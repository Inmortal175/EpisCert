"""Theme settings views (RF-24)."""
from django.http import HttpResponse
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.api.serializers.theme_settings import (
    ThemeSettingsReadSerializer,
    ThemeSettingsWriteSerializer,
)
from apps.infrastructure.storage import LocalFilesystemStorage
from apps.persistence.models import ThemeSettings


def _get_or_default() -> ThemeSettings:
    """Obtén el singleton o devuelve un default sin guardar en BD."""
    return ThemeSettings.objects.first() or ThemeSettings(id=1)


class ThemeSettingsView(APIView):
    """Admin: GET/PUT /theme-settings (autenticado por default)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Devuelve la configuración de tema actual."""
        settings_obj = _get_or_default()
        return Response(ThemeSettingsReadSerializer(settings_obj).data)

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

    def get(self, request):
        """Devuelve color primario + logo_url públicamente (sin logo binario)."""
        settings_obj = _get_or_default()
        return Response(ThemeSettingsReadSerializer(settings_obj).data)


class PublicThemeLogoView(APIView):
    """Público: GET /public/theme-settings/logo (stream del logo singleton)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        """Stream del asset logo del singleton ThemeSettings.

        - 404 si no hay logo_asset configurado.
        - 200 con el binario si lo hay (cache: immutable, 1 año).
        """
        settings_obj = _get_or_default()
        if not settings_obj.logo_asset_id:
            return Response({"detail": "No logo configured."}, status=404)

        asset = settings_obj.logo_asset
        if not asset:
            return Response({"detail": "Logo asset not found."}, status=404)

        data = LocalFilesystemStorage().get(asset.uri)
        response = HttpResponse(data, content_type=asset.mime)
        response["Content-Disposition"] = "inline"
        response["Cache-Control"] = "public, max-age=31536000, immutable"
        return response
