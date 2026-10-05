"""AuditLog serializer (RF-14)."""
from rest_framework import serializers

from apps.persistence.models import AuditLog


class AuditLogReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "entity_type",
            "entity_id",
            "action",
            "actor",
            "metadata",
            "created_at",
        ]
