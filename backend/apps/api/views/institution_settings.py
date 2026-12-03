"""Identidad institucional: administración, vista previa y lectura pública del nombre (RF-25, RN-25.9, RN-25.14)."""
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.application.institution.service import InstitutionSettingsService


class PublicInstitutionSettingsSerializer(serializers.Serializer):
    entity_name = serializers.CharField(read_only=True)


class InstitutionSettingsSerializer(serializers.Serializer):
    entity_name = serializers.CharField(max_length=150, allow_blank=True, required=False, default="")
    pdf_author = serializers.CharField(max_length=120, allow_blank=True, required=False, default="")
    certificate_email_subject = serializers.CharField(max_length=150)
    certificate_email_body = serializers.CharField(max_length=2000)
    # Sin max_length: los límites los valida el dominio y responde con código de error propio (RN-25.12).
    contact_email = serializers.CharField(allow_blank=True, required=False, default="")
    contact_phone = serializers.CharField(allow_blank=True, required=False, default="")
    website = serializers.CharField(allow_blank=True, required=False, default="")
    address = serializers.CharField(allow_blank=True, required=False, default="")


def _payload(identity) -> dict:
    return {
        "entity_name": identity.entity_name,
        "pdf_author": identity.pdf_author,
        "certificate_email_subject": identity.certificate_email_subject,
        "certificate_email_body": identity.certificate_email_body,
        "contact_email": identity.contact_email,
        "contact_phone": identity.contact_phone,
        "website": identity.website,
        "address": identity.address,
    }


class InstitutionSettingsView(APIView):
    """Administrador: GET/PUT /institution-settings."""

    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["institution"], responses={200: InstitutionSettingsSerializer})
    def get(self, request):
        return Response(_payload(InstitutionSettingsService().get()))

    @extend_schema(
        tags=["institution"],
        request=InstitutionSettingsSerializer,
        responses={200: InstitutionSettingsSerializer},
    )
    def put(self, request):
        data = InstitutionSettingsSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        identity = InstitutionSettingsService().update(**data.validated_data)
        return Response(_payload(identity))


class InstitutionEmailPreviewView(APIView):
    """Administrador: POST /institution-settings/preview. Devuelve el HTML del correo, sin guardar (RN-25.14)."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["institution"],
        request=InstitutionSettingsSerializer,
        responses={200: OpenApiTypes.STR},
    )
    def post(self, request):
        data = InstitutionSettingsSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        html = InstitutionSettingsService().preview(**data.validated_data)
        return HttpResponse(html, content_type="text/html; charset=utf-8")


class PublicInstitutionSettingsView(APIView):
    """Público: GET /public/institution-settings. Solo expone el nombre (RN-25.9)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(tags=["institution"], responses={200: PublicInstitutionSettingsSerializer})
    def get(self, request):
        return Response({"entity_name": InstitutionSettingsService().get().display_name})
