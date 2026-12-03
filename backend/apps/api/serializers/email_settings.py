"""EmailSettings serializers (RF-22, INV-12)."""
from rest_framework import serializers

from apps.persistence.models import EmailSettings


class EmailSettingsReadSerializer(serializers.ModelSerializer):
    configured = serializers.BooleanField(read_only=True)
    # Indica si hay contraseña guardada cifrada; nunca devuelve la contraseña.
    password_set = serializers.SerializerMethodField()

    def get_password_set(self, obj) -> bool:
        return bool(obj.password_encrypted)

    class Meta:
        model = EmailSettings
        fields = [
            "configured",
            "password_set",
            "host",
            "port",
            "username",
            "from_name",
            "from_email",
            "use_tls",
            "updated_at",
        ]


class EmailSettingsWriteSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = EmailSettings
        fields = [
            "host",
            "port",
            "username",
            "password",
            "from_name",
            "from_email",
            "use_tls",
        ]


class EmailTestRequestSerializer(serializers.Serializer):
    to = serializers.EmailField()


class EmailTestResultSerializer(serializers.Serializer):
    sent = serializers.BooleanField()
    detail = serializers.CharField(required=False, allow_blank=True)
