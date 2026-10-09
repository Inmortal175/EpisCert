"""EmailLog serializer (RF-22, T-115)."""
from rest_framework import serializers

from apps.persistence.models import EmailLog


class EmailLogReadSerializer(serializers.ModelSerializer):
    certificate_id = serializers.UUIDField(read_only=True, allow_null=True)
    email = serializers.EmailField(read_only=True, allow_null=True, allow_blank=True)

    class Meta:
        model = EmailLog
        fields = [
            "id",
            "certificate_id",
            "email",
            "status",
            "reason",
            "sent_at",
            "created_at",
        ]
