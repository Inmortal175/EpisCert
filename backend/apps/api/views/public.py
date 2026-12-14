"""Public verification views (RF-11, RF-12, RF-20).

No authentication is required, but these endpoints apply rate limiting,
uniform responses, field whitelisting and auditing (ADR-011).
"""
import re

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.api.net import client_ip
from apps.api.pdf_download import pdf_download_response
from apps.api.serializers.public import (
    CertificateListSerializer,
    CertificateViewSerializer,
)
from apps.api.throttling import (
    PublicDniThrottle,
    PublicIPThrottle,
    RateLimitHeadersMixin,
)
from apps.api.timing import MinimumResponseTimeMixin
from apps.application.verification import VerificationService

DNI_PATTERN = re.compile(r"^\d{8}$")


class PublicVerifyByDniView(MinimumResponseTimeMixin, RateLimitHeadersMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicIPThrottle, PublicDniThrottle]

    @extend_schema(
        operation_id="public_verify_by_dni",
        description="Verifica los certificados de un titular por su DNI, sin exponer datos personales.",
        parameters=[
            OpenApiParameter(
                name="dni",
                type=str,
                location=OpenApiParameter.QUERY,
                required=True,
                description="DNI de 8 dígitos del titular.",
            )
        ],
        responses={200: CertificateListSerializer},
    )
    def get(self, request):
        dni = request.query_params.get("dni", "")
        if not DNI_PATTERN.match(dni):
            raise ValidationError({"dni": ["El DNI debe tener 8 dígitos."]})

        summaries = VerificationService().by_dni(dni, ip=client_ip(request))
        serializer = CertificateListSerializer({"certificates": summaries})
        return Response(serializer.data)


class PublicVerifyByTokenView(MinimumResponseTimeMixin, RateLimitHeadersMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicIPThrottle]

    @extend_schema(
        operation_id="public_verify_by_token",
        description="Verifica un certificado por su token QR, sin exponer datos personales.",
        responses={200: CertificateViewSerializer},
    )
    def get(self, request, token):
        certificate = VerificationService().by_token(token, ip=client_ip(request))
        return Response(CertificateViewSerializer(certificate).data)


class PublicCertificateDownloadView(MinimumResponseTimeMixin, RateLimitHeadersMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicIPThrottle]

    @extend_schema(
        operation_id="public_certificate_download",
        description=(
            "Descarga el PDF del certificado a partir del token QR, sin sesión "
            "de administrador (RF-15, RN-15.3)."
        ),
        responses={200: OpenApiTypes.BINARY},
    )
    def get(self, request, token):
        document = VerificationService().document_by_token(
            token, ip=client_ip(request)
        )
        return pdf_download_response(
            request,
            pdf_uri=document.pdf_uri,
            pdf_sha256=document.pdf_sha256,
            filename=f"certificate-{document.certificate_id}.pdf",
        )


class PublicOrderDownloadView(MinimumResponseTimeMixin, RateLimitHeadersMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicIPThrottle]

    @extend_schema(
        operation_id="public_order_download",
        description=(
            "Descarga el PDF firmado de la orden bajo la que se emitió el certificado "
            "(RN-26.21). 404 si el certificado no tiene orden o el PDF no es publicable (RN-26.28)."
        ),
        responses={200: OpenApiTypes.BINARY},
    )
    def get(self, request, token):
        document = VerificationService().order_document_by_token(token, ip=client_ip(request))
        return pdf_download_response(
            request,
            pdf_uri=document.order_pdf_uri,
            pdf_sha256=document.order_pdf_sha256,
            filename=f"orden-{document.order_code}.pdf",
        )
