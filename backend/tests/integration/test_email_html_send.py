"""Envío del correo de certificado: HTML con botón, sin PDF adjunto, remitente con nombre (RF-22, T-225)."""
import pytest
from django.conf import settings
from django.core import mail

from apps.application.email_sending import EmailSendingService
from apps.persistence.models import InstitutionSettings

from ._email_factories import build_enrollment_with_certificates, configure_email_settings

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-22")]


@pytest.fixture(autouse=True)
def _tmp_storage(storage_tmp):
    yield


@pytest.fixture(autouse=True)
def _clear_outbox():
    mail.outbox.clear()
    yield
    mail.outbox.clear()


def test_send_emails_sends_html_with_button_and_no_attachment():
    """Falla hoy: el correo sale con PDF adjunto y sin versión HTML."""
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(1)

    EmailSendingService().send_batch(enrollment)

    message = mail.outbox[0]
    assert message.attachments == []
    html = [content for content, mime in message.alternatives if mime == "text/html"][0]
    assert "Verificar certificado" in html
    assert "/verify/token-0" in html


def test_send_emails_footer_includes_contact_data():
    """Falla hoy: el pie del correo no muestra los datos de contacto de la identidad."""
    configure_email_settings()
    InstitutionSettings.objects.create(id=1, entity_name="Universidad Demo",
                                       contact_email="informes@demo.edu.pe", website="https://demo.edu.pe")
    enrollment, _ = build_enrollment_with_certificates(1)

    EmailSendingService().send_batch(enrollment)

    html = [content for content, mime in mail.outbox[0].alternatives if mime == "text/html"][0]
    assert 'href="mailto:informes@demo.edu.pe"' in html
    assert 'href="https://demo.edu.pe"' in html


def test_send_emails_uses_entity_name_as_sender_display_name():
    """Falla hoy: el remitente usa solo el nombre de la configuración SMTP."""
    configure_email_settings()
    InstitutionSettings.objects.create(id=1, entity_name="Universidad Demo")
    enrollment, _ = build_enrollment_with_certificates(1)

    EmailSendingService().send_batch(enrollment)

    assert "Universidad Demo" in mail.outbox[0].from_email


def test_send_emails_sends_link_even_when_pdf_is_missing():
    """Falla hoy: sin PDF legible el certificado queda como error pdf_unavailable."""
    configure_email_settings()
    enrollment, certificates = build_enrollment_with_certificates(1)
    certificates[0].pdf_uri = "file:///no-existe/certificado.pdf"
    certificates[0].save(update_fields=["pdf_uri"])

    result = EmailSendingService().send_batch(enrollment)

    assert (result.sent, result.errors) == (1, 0)
    assert len(mail.outbox) == 1


def test_send_emails_default_logo_is_not_embedded_in_email():
    """Falla hoy: el SVG por defecto se incrusta y los clientes de correo no lo muestran."""
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(1)

    EmailSendingService().send_batch(enrollment)

    html = [content for content, mime in mail.outbox[0].alternatives if mime == "text/html"][0]
    assert "<img" not in html


def test_send_emails_uploaded_logo_is_embedded_in_email():
    """Falla hoy: con un logo subido el correo no lo incluye (la plantilla no recibe logo)."""
    from apps.persistence.models import Asset, ThemeSettings

    configure_email_settings()
    asset = Asset.objects.create(kind="logo", uri="file:///logo.png", sha256="0" * 64, mime="image/png")
    ThemeSettings.objects.create(id=1, logo_asset=asset)
    enrollment, _ = build_enrollment_with_certificates(1)

    EmailSendingService().send_batch(enrollment)

    html = [content for content, mime in mail.outbox[0].alternatives if mime == "text/html"][0]
    assert f"{settings.PUBLIC_BASE_URL}/api/v1/public/theme-settings/logo" in html


def test_send_emails_sends_text_part_with_same_content_and_no_markup():
    """Falla hoy: la parte de texto no incluye el enlace con etiqueta ni los datos de contacto."""
    configure_email_settings()
    InstitutionSettings.objects.create(id=1, entity_name="Universidad Demo",
                                       contact_email="informes@demo.edu.pe")
    enrollment, _ = build_enrollment_with_certificates(1)

    EmailSendingService().send_batch(enrollment)

    text = mail.outbox[0].body
    assert text.startswith("Hola ")
    assert "/verify/token-0" in text
    assert "Correo: informes@demo.edu.pe" in text
    assert "<" not in text
