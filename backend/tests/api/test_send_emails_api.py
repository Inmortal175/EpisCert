"""Endpoint POST /enrollments/{id}/send-emails: 429 con resultado parcial y `force` por esquema (RF-22, RNF-39)."""
from datetime import UTC, datetime, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APIClient

from apps.persistence.models import EmailLog

from ..integration._email_factories import (
    build_enrollment_with_certificates,
    configure_email_settings,
)

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-22")]


@pytest.fixture(autouse=True)
def _tmp_storage(storage_tmp):
    yield


@pytest.fixture
def auth_client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    client = APIClient()
    client.post("/api/v1/auth/login", {"username": "admin", "password": "secret-pass-123"}, format="json")
    return client


@pytest.mark.rnf("RNF-39")
def test_send_emails_api_returns_429_with_retry_after_and_partial_result(auth_client):
    """Falla hoy: la respuesta es 200 y no hay campo `deferred`."""
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(3)

    with override_settings(EMAIL_RATE_LIMIT_PER_MIN=1, EMAIL_RATE_LIMIT_PER_DAY=500):
        response = auth_client.post(
            f"/api/v1/enrollments/{enrollment.id}/send-emails",
            {"force": False}, format="json",
        )

    body = response.json()
    assert body["sent"] == 1
    assert response.status_code == 429
    assert body["limit_window"] == "minute"
    assert 1 <= int(response["Retry-After"]) <= 60
    assert body["code"] == "email_rate_limited"
    assert body["deferred"] == 2
    assert body["errors"] == 0


@pytest.mark.rnf("RNF-39")
def test_send_emails_api_daily_quota_retry_after_follows_oldest_attempt(auth_client):
    """Falla hoy: no existe limit_window y Retry-After es fijo."""
    configure_email_settings()
    enrollment, certificates = build_enrollment_with_certificates(2)
    EmailLog.objects.create(
        certificate=certificates[0],
        email="p0@example.com",
        status="sent",
        sent_at=datetime.now(UTC) - timedelta(hours=1),
    )

    with override_settings(EMAIL_RATE_LIMIT_PER_MIN=30, EMAIL_RATE_LIMIT_PER_DAY=1):
        response = auth_client.post(
            f"/api/v1/enrollments/{enrollment.id}/send-emails",
            {"force": False}, format="json",
        )

    body = response.json()
    assert response.status_code == 429
    assert body["limit_window"] == "day"
    assert body["deferred"] == 1
    # El intento más antiguo de las últimas 24 h salió hace 1 h: quedan unas 23 h.
    assert 82000 <= int(response["Retry-After"]) <= 82800


@pytest.mark.rnf("RNF-39")
def test_send_emails_api_returns_200_when_whole_batch_fits(auth_client):
    """Falla hoy: no existe el campo `deferred` en la respuesta."""
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(2)

    with override_settings(EMAIL_RATE_LIMIT_PER_MIN=30, EMAIL_RATE_LIMIT_PER_DAY=500):
        response = auth_client.post(
            f"/api/v1/enrollments/{enrollment.id}/send-emails",
            {"force": False}, format="json",
        )

    assert response.status_code == 200
    assert response.json()["deferred"] == 0


def test_send_emails_rejects_non_boolean_force(auth_client):
    """Falla hoy: la vista no valida `force` y responde 200."""
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(1)

    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/send-emails",
        {"force": "quizas"}, format="json",
    )

    assert response.status_code == 400


def test_send_emails_force_string_false_does_not_resend(auth_client):
    """Falla hoy: bool("false") es True, así que se reenvía."""
    from django.core import mail

    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(1)
    auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/send-emails",
        {"force": False}, format="json",
    )
    mail.outbox.clear()

    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/send-emails",
        {"force": "false"}, format="multipart",
    )

    assert len(mail.outbox) == 0
    assert response.status_code == 200
    assert response.json()["skipped"] == 1
