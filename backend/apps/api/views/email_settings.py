"""Email settings views (RF-22)."""
import logging
import smtplib

from django.core.mail import EmailMessage
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.api.serializers.email_settings import (
    EmailSettingsReadSerializer,
    EmailSettingsWriteSerializer,
    EmailTestRequestSerializer,
    EmailTestResultSerializer,
)
from apps.domain.exceptions import DomainError
from apps.infrastructure.email.smtp import build_smtp_connection
from apps.persistence.models import EmailSettings

logger = logging.getLogger(__name__)


def _get_or_default() -> EmailSettings:
    return EmailSettings.objects.first() or EmailSettings(id=1)


class EmailSettingsView(APIView):
    @extend_schema(responses=EmailSettingsReadSerializer)
    def get(self, request):
        return Response(EmailSettingsReadSerializer(_get_or_default()).data)

    @extend_schema(
        request=EmailSettingsWriteSerializer,
        responses=EmailSettingsReadSerializer,
    )
    def put(self, request):
        settings_obj = _get_or_default()
        serializer = EmailSettingsWriteSerializer(
            settings_obj, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        password = data.pop("password", None)
        for attr, value in data.items():
            setattr(settings_obj, attr, value)
        if password:
            settings_obj.set_password(password)
        settings_obj.save()
        return Response(EmailSettingsReadSerializer(settings_obj).data)


class EmailSettingsTestView(APIView):
    @extend_schema(
        request=EmailTestRequestSerializer,
        responses=EmailTestResultSerializer,
    )
    def post(self, request):
        serializer = EmailTestRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        to = serializer.validated_data["to"]
        settings_obj = EmailSettings.objects.first()
        if settings_obj is None or not settings_obj.configured:
            raise DomainError("email_not_configured")
        try:
            EmailMessage(
                subject="Prueba de configuración SMTP",
                body="Este es un correo de prueba del sistema de certificados.",
                from_email=settings_obj.from_email,
                to=[to],
                connection=build_smtp_connection(settings_obj),
            ).send(fail_silently=False)
        except smtplib.SMTPAuthenticationError as exc:
            logger.warning("Prueba SMTP: credenciales rechazadas (%s)", exc.smtp_code)
            raise DomainError("email_authentication_failed") from exc
        except (smtplib.SMTPException, OSError) as exc:
            logger.warning("Prueba SMTP: fallo de conexión (%s)", type(exc).__name__)
            raise DomainError("email_connection_failed") from exc
        return Response({"sent": True, "detail": "Correo de prueba enviado."})
