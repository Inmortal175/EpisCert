"""Correo de certificados con asunto y cuerpo configurados (RF-25, RN-25.5 y RN-25.6)."""
import pytest
from django.core import mail

from apps.application.email_sending import EmailSendingService
from apps.persistence.models import InstitutionSettings

from ._email_factories import build_enrollment_with_certificates, configure_email_settings

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-25")]


@pytest.fixture(autouse=True)
def _tmp_storage(storage_tmp):
    yield


def test_send_emails_uses_configured_subject_and_body():
    """Falla hoy: el asunto y el cuerpo están escritos a mano en el servicio."""
    configure_email_settings()
    InstitutionSettings.objects.create(
        id=1,
        entity_name="Instituto Demo",
        pdf_author="Instituto Demo",
        certificate_email_subject="Su certificado",
        certificate_email_body="Hola {full_name}, revise {verification_url}",
    )
    enrollment, _ = build_enrollment_with_certificates(1)

    EmailSendingService().send_batch(enrollment)

    message = mail.outbox[0]
    assert message.subject == "Su certificado"
    # La parte de texto conserva el cuerpo configurado y añade el enlace etiquetado (RN-25.16).
    assert "Hola Persona 0, revise" in message.body
    assert "/verify/token-0" in message.body
