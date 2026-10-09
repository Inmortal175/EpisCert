"""EmailLog views (RF-22, T-115)."""
from rest_framework import viewsets

from apps.api.serializers.email_log import EmailLogReadSerializer
from apps.persistence.models import EmailLog


class EmailLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = EmailLogReadSerializer
    http_method_names = ["get", "head", "options"]

    def get_queryset(self):
        queryset = EmailLog.objects.all().order_by("-created_at")
        enrollment_id = self.request.query_params.get("enrollment_id")
        if enrollment_id:
            queryset = queryset.filter(
                certificate__person_enrollment__enrollment_id=enrollment_id
            )
        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)
        return queryset
