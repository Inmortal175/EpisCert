"""Asset serializers (RF-06, T-096/T-098)."""
import hashlib

from rest_framework import serializers

from apps.api.image_validation import detect_image_type, is_within_size_limit
from apps.persistence.models import Asset


class AssetReadSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = ["id", "kind", "mime", "sha256", "url", "created_at"]

    def get_url(self, obj: Asset) -> str:
        return f"/api/v1/assets/{obj.id}/content"


class AssetWriteSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["signature", "seal", "logo"])
    file = serializers.FileField(write_only=True)

    def validate_file(self, value):
        data = value.read()
        value.seek(0)
        if not is_within_size_limit(data):
            raise serializers.ValidationError("La imagen supera el tamaño máximo (5 MB).")
        detected = detect_image_type(data)
        if detected is None:
            raise serializers.ValidationError(
                "Formato de imagen no soportado (PNG, JPEG, GIF o WEBP)."
            )
        self._detected = detected
        self._sha256 = hashlib.sha256(data).hexdigest()
        return value

    def create(self, validated_data):
        from apps.infrastructure.storage import LocalFilesystemStorage

        upload = validated_data["file"]
        kind = validated_data["kind"]
        detected = self._detected
        data = upload.read()
        storage = LocalFilesystemStorage()
        key = f"assets/{kind}/{self._sha256}{detected.extension}"
        uri = storage.save(data, key)
        return Asset.objects.create(
            kind=kind,
            uri=uri,
            sha256=self._sha256,
            mime=detected.mime,
        )
