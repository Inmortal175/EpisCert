"""Certificate views (RF-13, RF-15)."""
from django.http import HttpResponse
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


class CertificateViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CertificateReadSerializer

    def get_queryset(self):
        return Certificate.objects.select_related(
            "template_version__template", "verification_token", "revocation"
        ).order_by("-issued_at")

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
