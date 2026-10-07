"""AuditLog views (RF-14, RF-17)."""
from rest_framework import viewsets

from apps.api.serializers.audit import AuditLogReadSerializer
from apps.persistence.models import AuditLog


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    http_method_names = ["get", "head", "options"]
    serializer_class = AuditLogReadSerializer

    def get_queryset(self):
        queryset = AuditLog.objects.all().order_by("-created_at")
        action = self.request.query_params.get("action")
        if action:
            queryset = queryset.filter(action=action)
        entity_type = self.request.query_params.get("entity_type")
        if entity_type:
            queryset = queryset.filter(entity_type=entity_type)
        date_from = self.request.query_params.get("from")
        if date_from:
            queryset = queryset.filter(created_at__gte=date_from)
        date_to = self.request.query_params.get("to")
        if date_to:
            queryset = queryset.filter(created_at__lte=date_to)
        return queryset
