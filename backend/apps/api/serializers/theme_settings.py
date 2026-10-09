"""ThemeSettings serializers (RF-24, INV-13)."""
from rest_framework import serializers

from apps.persistence.models import ThemeSettings


class ThemeSettingsReadSerializer(serializers.ModelSerializer):
    """Read: devuelve primary_color + logo_url (derivado de logo_asset)."""

    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = ThemeSettings
        fields = ["primary_color", "logo_url", "updated_at"]

    def get_logo_url(self, obj: ThemeSettings) -> str | None:
        """Si hay logo_asset, devuelve URL del endpoint público acotado."""
        if obj.logo_asset_id:
            return "/api/v1/public/theme-settings/logo"
        return None


class ThemeSettingsWriteSerializer(serializers.ModelSerializer):
    """Write: acepta primary_color + logo_asset_id."""

    class Meta:
        model = ThemeSettings
        fields = ["primary_color", "logo_asset_id"]
