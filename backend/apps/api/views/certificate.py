"""Certificate views (RF-13, RF-15)."""
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.api.serializers.certificate import (
    CertificateReadSerializer,
    CertificateRevocationReadSerializer,
)
from apps.application.registry import get_repository
from apps.application.revocation import RevocationService
from apps.persistence.models import Certificate

_LIST_PARAMETERS = [
    OpenApiParameter(
        "certificate_type_id",
        OpenApiTypes.UUID,
        OpenApiParameter.QUERY,
        description="Filtra por tipo de certificado.",
    ),
    OpenApiParameter(
        "status",
        OpenApiTypes.STR,
        OpenApiParameter.QUERY,
        enum=["issued", "revoked"],
        description="Filtra por estado derivado (revocación).",
    ),
    OpenApiParameter(
        "person_enrollment_id",
        OpenApiTypes.UUID,
        OpenApiParameter.QUERY,
        description="Filtra por inscripción de la persona.",
    ),
]


class CertificateViewSet(viewsets.ReadOnlyModelViewSet):
    http_method_names = ["get", "post", "head", "options"]
    serializer_class = CertificateReadSerializer

    def get_queryset(self):
        queryset = Certificate.objects.select_related(
            "template_version__template__certificate_type",
            "person_enrollment__person",
            "verification_token",
            "revocation",
        ).order_by("-issued_at")
        if self.action != "list":
            return queryset

        certificate_type_id = self.request.query_params.get("certificate_type_id")
        if certificate_type_id:
            queryset = queryset.filter(
                template_version__template__certificate_type_id=certificate_type_id
            )

        status_param = self.request.query_params.get("status")
        if status_param == "issued":
            queryset = queryset.filter(revocation__isnull=True)
        elif status_param == "revoked":
            queryset = queryset.filter(revocation__isnull=False)

        person_enrollment_id = self.request.query_params.get("person_enrollment_id")
        if person_enrollment_id:
            queryset = queryset.filter(person_enrollment_id=person_enrollment_id)

        return queryset

    @extend_schema(parameters=_LIST_PARAMETERS)
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None):
        certificate = self.get_object()
        data = get_repository("storage").get(certificate.pdf_uri)
        response = HttpResponse(data, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="{certificate.id}.pdf"'
        )
        return response

    @action(detail=True, methods=["post"], url_path="revoke")
    def revoke(self, request, pk=None):
        reason = request.data.get("reason", "")
        if not isinstance(reason, str) or len(reason.strip()) < 5:
            raise ValidationError({"reason": ["Mínimo 5 caracteres."]})
        revocation = RevocationService().revoke(
            pk, reason, actor=request.user.username
        )
        return Response(CertificateRevocationReadSerializer(revocation).data)
