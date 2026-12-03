"""ThemeSettings serializers (RF-24, INV-13)."""
from rest_framework import serializers

from apps.persistence.models import Asset, ThemeSettings


class ThemeSettingsReadSerializer(serializers.ModelSerializer):
    """Read: primary_color + logo_url. Siempre hay logo: si no se carga uno, es el por defecto."""

    logo_url = serializers.SerializerMethodField()
    logo_is_default = serializers.SerializerMethodField()

    class Meta:
        model = ThemeSettings
        fields = ["primary_color", "logo_url", "logo_is_default", "updated_at"]

    def get_logo_url(self, obj: ThemeSettings) -> str:
        # La versión cambia con cada logo: así ningún navegador muestra una imagen vieja.
        version = obj.logo_asset_id or "default"
        return f"/api/v1/public/theme-settings/logo?v={version}"

    def get_logo_is_default(self, obj: ThemeSettings) -> bool:
        return not obj.logo_asset_id


class ThemeSettingsWriteSerializer(serializers.ModelSerializer):
    """Write: acepta primary_color + logo_asset_id (null restaura el logo por defecto)."""

    # Declarado: como atributo del modelo (`logo_asset_id`) DRF lo omitiría en silencio.
    logo_asset_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = ThemeSettings
        fields = ["primary_color", "logo_asset_id"]

    def validate(self, attrs):
        asset_ref = attrs.get("logo_asset_id")
        if asset_ref is not None:
            asset_id = getattr(asset_ref, "id", asset_ref)
            asset = Asset.objects.filter(id=asset_id).first()
            if asset is None:
                raise serializers.ValidationError({"logo_asset_id": "El activo no existe."})
            if asset.kind != "logo":
                raise serializers.ValidationError(
                    {"logo_asset_id": "El activo debe ser de tipo logo."}
                )
        return attrs
