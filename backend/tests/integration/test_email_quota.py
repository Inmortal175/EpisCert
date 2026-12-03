"""Cuota de envío por ventana, PDF obligatorio y resultado por destinatario (RF-22, RNF-39).

Pruebas rojas de la corrección del envío por promoción. Cada una indica en su
docstring la razón por la que debe fallar hoy con el código actual.
"""
import smtplib
from datetime import UTC, datetime, timedelta

import pytest
from django.core import mail
from django.test import override_settings

from apps.application.email_sending import EmailSendingService
from apps.persistence.models import EmailLog

from ._email_factories import (
    build_enrollment_with_certificates,
    configure_email_settings,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _tmp_storage(storage_tmp):
    yield


@pytest.fixture(autouse=True)
def _clear_outbox():
    mail.outbox.clear()
    yield
    mail.outbox.clear()


class _CountingFailingSender:
    """Doble de EmailSender que siempre falla con SMTPException y cuenta intentos."""

    def __init__(self) -> None:
        self.calls = 0

    def send(self, **kwargs) -> None:
        self.calls += 1
        raise smtplib.SMTPException("421 servicio no disponible")


@pytest.mark.rf("RF-22")
@pytest.mark.rnf("RNF-39")
def test_send_emails_enforces_daily_quota_and_defers_rest():
    """Falla hoy: PER_DAY no se consulta y se envían 3 correos."""
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(3)

    with override_settings(EMAIL_RATE_LIMIT_PER_MIN=30, EMAIL_RATE_LIMIT_PER_DAY=2):
        result = EmailSendingService().send_batch(enrollment)

    assert len(mail.outbox) == 2
    assert EmailLog.objects.filter(status="error").count() == 0
    assert (result.sent, result.errors, result.deferred) == (2, 0, 1)


@pytest.mark.rf("RF-22")
def test_send_emails_already_sent_stays_skipped_when_limit_reached():
    """Falla hoy: el certificado ya enviado queda como error rate_limit_exceeded."""
    configure_email_settings()
    enrollment, certificates = build_enrollment_with_certificates(2)
    EmailLog.objects.create(
        certificate=certificates[1],
        email="p1@example.com",
        status="sent",
        sent_at=datetime.now(UTC) - timedelta(minutes=5),
    )

    with override_settings(EMAIL_RATE_LIMIT_PER_MIN=1, EMAIL_RATE_LIMIT_PER_DAY=500):
        result = EmailSendingService().send_batch(enrollment)

    assert EmailLog.objects.filter(certificate=certificates[1], status="error").count() == 0
    assert (result.sent, result.skipped, result.errors) == (1, 1, 0)
    assert "already_sent" in result.skipped_reasons


@pytest.mark.rf("RF-22")
@pytest.mark.rnf("RNF-39")
def test_send_emails_with_exhausted_quota_sends_nothing_and_writes_no_logs():
    """Falla hoy: send_batch no consulta el historial por minuto y envía el pendiente."""
    configure_email_settings()
    enrollment, certificates = build_enrollment_with_certificates(2)
    EmailLog.objects.create(
        certificate=certificates[0],
        email="p0@example.com",
        status="sent",
        sent_at=datetime.now(UTC),
    )
    logs_before = EmailLog.objects.count()

    with override_settings(EMAIL_RATE_LIMIT_PER_MIN=1, EMAIL_RATE_LIMIT_PER_DAY=500):
        result = EmailSendingService().send_batch(enrollment)

    # No hay intentos SMTP ni registros de envío nuevos. Los `skipped` (ya enviado) sí se registran.
    assert len(mail.outbox) == 0
    assert EmailLog.objects.exclude(status="skipped").count() == logs_before
    assert (result.sent, result.deferred) == (0, 1)


@pytest.mark.rf("RF-22")
@pytest.mark.rnf("RNF-39")
def test_send_emails_deferred_by_quota_creates_no_error_logs():
    """Falla hoy: hay 3 registros error/rate_limit_exceeded."""
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(5)

    with override_settings(EMAIL_RATE_LIMIT_PER_MIN=2, EMAIL_RATE_LIMIT_PER_DAY=500):
        result = EmailSendingService().send_batch(enrollment)

    assert len(mail.outbox) == 2
    assert EmailLog.objects.filter(status="error").count() == 0
    assert (result.sent, result.errors, result.deferred) == (2, 0, 3)


@pytest.mark.rf("RF-22")
@pytest.mark.rnf("RNF-39")
def test_send_emails_smtp_failures_count_toward_minute_quota():
    """Falla hoy: cada pulsación tiene su propio contador; la segunda intenta 2 envíos más.

    `failing_sender` es un doble de EmailSender que lanza SMTPException; no es un mock de la base de datos.
    """
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(5)
    failing_sender = _CountingFailingSender()

    with override_settings(EMAIL_RATE_LIMIT_PER_MIN=2, EMAIL_RATE_LIMIT_PER_DAY=500):
        EmailSendingService(email_sender=failing_sender).send_batch(enrollment)
        second = EmailSendingService(email_sender=failing_sender).send_batch(enrollment)

    assert failing_sender.calls == 2
    assert (second.sent, second.errors, second.deferred) == (0, 0, 5)


@pytest.mark.rf("RF-22")
def test_count_smtp_attempts_since_includes_smtp_failures_and_excludes_local_errors():
    """Falla hoy: count_smtp_attempts_since no existe en el repositorio."""
    from apps.persistence.repositories.email_log import DjangoEmailLogRepository

    _, certificates = build_enrollment_with_certificates(1)
    certificate = certificates[0]
    now = datetime.now(UTC)
    EmailLog.objects.create(certificate=certificate, email="a@x.com", status="sent", sent_at=now)
    EmailLog.objects.create(certificate=certificate, email="b@x.com", status="error", reason="send_error")
    EmailLog.objects.create(certificate=certificate, email="c@x.com", status="error", reason="pdf_unavailable")
    EmailLog.objects.create(certificate=certificate, email="d@x.com", status="skipped", reason="revoked")

    assert DjangoEmailLogRepository().count_smtp_attempts_since(now - timedelta(minutes=1)) == 2