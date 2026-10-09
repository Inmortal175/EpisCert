"""Envío de certificados por email — RF-22, US-10, RNF-39/41, INV-10.

Tests rojos (FASE B): `EmailSendingService` (y `EmailSender`) no existen.

Seam asumido:
- `apps.application.email_sending.EmailSendingService(email_sender=None)`
- `.send_batch(enrollment, *, force=False)` → resultado con
  `sent`, `skipped`, `errors`, `skipped_reasons`, `error_details`.
- Puerto `EmailSender.send(*, to, subject, body)` (DIP, ADR-020).
- `settings.EMAIL_RATE_LIMIT_PER_MIN` / `EMAIL_RATE_LIMIT_PER_DAY`.

Decisión de rate limit (documentada): se envía hasta el límite y el resto
se marca como `error` con código `rate_limit_exceeded`.
"""
from datetime import UTC, datetime

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from rest_framework.test import APIClient

from apps.application.email_sending import EmailSendingService
from apps.domain.exceptions import DomainError
from apps.persistence.models import CertificateRevocation

from ._email_factories import (
    build_enrollment_with_certificates,
    configure_email_settings,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_outbox():
    mail.outbox.clear()
    yield
    mail.outbox.clear()


@pytest.fixture
def auth_client(db):
    get_user_model().objects.create_user(
        username="admin", password="secret-pass-123"
    )
    client = APIClient()
    client.post(
        "/api/v1/auth/login",
        {"username": "admin", "password": "secret-pass-123"},
        format="json",
    )
    return client


class _FailingSender:
    """EmailSender de prueba que falla para un destinatario concreto."""

    def __init__(self, fail_for: str) -> None:
        self._fail_for = fail_for

    def send(self, *, to: str, subject: str, body: str) -> None:
        if to == self._fail_for:
            raise RuntimeError("smtp boom")


def test_send_emails_to_enrollment_participants():
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(3)

    result = EmailSendingService().send_batch(enrollment)

    assert (result.sent, result.skipped, result.errors) == (3, 0, 0)
    assert len(mail.outbox) == 3
    bodies = [message.body for message in mail.outbox]
    for index in range(3):
        assert any(f"/verify/token-{index}" in body for body in bodies)


def test_send_emails_skips_missing_email():
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(
        3, emails=["a@example.com", "", "c@example.com"]
    )

    result = EmailSendingService().send_batch(enrollment)

    assert (result.sent, result.skipped, result.errors) == (2, 1, 0)
    assert "missing_email" in result.skipped_reasons


def test_send_emails_idempotent():
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(3)
    service = EmailSendingService()

    first = service.send_batch(enrollment)
    second = service.send_batch(enrollment)
    third = service.send_batch(enrollment, force=True)

    assert first.sent == 3
    assert second.sent == 0
    assert second.skipped == 3
    assert third.sent == 3


def test_send_emails_not_configured():
    enrollment, _ = build_enrollment_with_certificates(3)

    with pytest.raises(DomainError, match="email_not_configured"):
        EmailSendingService().send_batch(enrollment)


def test_send_emails_rate_limit():
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(5)

    with override_settings(EMAIL_RATE_LIMIT_PER_MIN=2):
        result = EmailSendingService().send_batch(enrollment)

    assert result.sent == 2
    assert result.errors == 3
    assert all(
        detail["code"] == "rate_limit_exceeded" for detail in result.error_details
    )


def test_send_emails_isolates_errors():
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(
        3, emails=["a@example.com", "bad@example.com", "c@example.com"]
    )
    sender = _FailingSender(fail_for="bad@example.com")

    result = EmailSendingService(email_sender=sender).send_batch(enrollment)

    assert (result.sent, result.skipped, result.errors) == (2, 0, 1)
    assert any(
        detail.get("email") == "bad@example.com"
        for detail in result.error_details
    )


def test_send_emails_revoked_certificate_skipped():
    configure_email_settings()
    enrollment, certificates = build_enrollment_with_certificates(3)
    CertificateRevocation.objects.create(
        certificate=certificates[0],
        reason="Error en los datos",
        revoked_at=datetime(2026, 1, 2, 12, 0, tzinfo=UTC),
    )

    result = EmailSendingService().send_batch(enrollment)

    assert (result.sent, result.skipped, result.errors) == (2, 1, 0)
    assert "revoked" in result.skipped_reasons


def test_send_emails_not_configured_returns_409(auth_client):
    enrollment, _ = build_enrollment_with_certificates(1)

    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/send-emails",
        {},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "email_not_configured"


class _CapturingSender:
    """EmailSender de prueba que captura el adjunto."""

    def __init__(self) -> None:
        self.attachments: list[tuple[bytes | None, str | None]] = []

    def send(
        self,
        *,
        to: str,
        subject: str,
        body: str,
        attachment: bytes | None = None,
        attachment_name: str | None = None,
    ) -> None:
        self.attachments.append((attachment, attachment_name))


def test_send_emails_attaches_certificate_pdf(storage_tmp):
    from apps.infrastructure.storage import LocalFilesystemStorage

    configure_email_settings()
    enrollment, certificates = build_enrollment_with_certificates(1)
    storage = LocalFilesystemStorage()
    uri = storage.save(
        b"%PDF-1.4 fake pdf", f"certificates/{certificates[0].id}.pdf"
    )
    certificates[0].pdf_uri = uri
    certificates[0].save(update_fields=["pdf_uri"])

    sender = _CapturingSender()
    result = EmailSendingService(email_sender=sender).send_batch(enrollment)

    assert result.sent == 1
    data, name = sender.attachments[0]
    assert data == b"%PDF-1.4 fake pdf"
    assert name == f"certificado-{certificates[0].id}.pdf"


def test_send_emails_without_readable_pdf_sends_no_attachment(storage_tmp):
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(1)

    sender = _CapturingSender()
    result = EmailSendingService(email_sender=sender).send_batch(enrollment)

    assert result.sent == 1
    assert sender.attachments[0] == (None, None)
