"""API de configuración SMTP — RF-22, RNF-40, INV-12.

Tests rojos (FASE B): los endpoints `/email-settings` no existen.
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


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


def test_get_email_settings_does_not_expose_password(auth_client):
    response = auth_client.get("/api/v1/email-settings")

    assert response.status_code == 200
    body = response.json()
    assert "password" not in body
    assert "password_encrypted" not in body


def test_put_email_settings_encrypts_password(auth_client):
    response = auth_client.put(
        "/api/v1/email-settings",
        {
            "host": "smtp.gmail.com",
            "port": 587,
            "username": "sender@example.com",
            "password": "secret",
            "from_email": "sender@example.com",
            "use_tls": True,
        },
        format="json",
    )

    assert response.status_code == 200
    assert "password" not in response.json()

    from apps.persistence.models import EmailSettings

    stored = EmailSettings.objects.get(id=1)
    assert "secret" not in stored.password_encrypted


# --- Botón «Probar conexión»: los fallos SMTP no deben ser un 500 (RF-22) ----------------


@pytest.fixture
def configured_client(auth_client):
    auth_client.put(
        "/api/v1/email-settings",
        {
            "host": "smtp.gmail.com",
            "port": 587,
            "username": "sender@example.com",
            "password": "secret",
            "from_email": "sender@example.com",
            "use_tls": True,
        },
        format="json",
    )
    return auth_client


def _fail_sending_with(monkeypatch, error):
    def boom(self, fail_silently=False):
        raise error

    monkeypatch.setattr("django.core.mail.EmailMessage.send", boom)


@pytest.mark.rf("RF-22")
def test_email_test_reports_a_dropped_smtp_connection_instead_of_a_500(configured_client, monkeypatch):
    import smtplib

    _fail_sending_with(monkeypatch, smtplib.SMTPServerDisconnected("Connection unexpectedly closed"))

    response = configured_client.post(
        "/api/v1/email-settings/test", {"to": "sender@example.com"}, format="json"
    )

    assert response.status_code == 502
    assert response["Content-Type"].startswith("application/problem+json")
    body = response.json()
    assert body["code"] == "email_connection_failed"
    assert "SMTP" in body["detail"]
    assert "Traceback" not in response.content.decode()


@pytest.mark.rf("RF-22")
def test_email_test_reports_rejected_credentials_with_the_app_password_hint(configured_client, monkeypatch):
    import smtplib

    _fail_sending_with(monkeypatch, smtplib.SMTPAuthenticationError(535, b"5.7.8 Username and Password not accepted"))

    response = configured_client.post(
        "/api/v1/email-settings/test", {"to": "sender@example.com"}, format="json"
    )

    assert response.status_code == 502
    body = response.json()
    assert body["code"] == "email_authentication_failed"
    assert "contraseña de aplicación" in body["detail"]
    assert "Username and Password" not in response.content.decode()


@pytest.mark.rf("RF-22")
def test_email_test_reports_an_unreachable_host(configured_client, monkeypatch):
    _fail_sending_with(monkeypatch, OSError("Network is unreachable"))

    response = configured_client.post(
        "/api/v1/email-settings/test", {"to": "sender@example.com"}, format="json"
    )

    assert response.status_code == 502
    assert response.json()["code"] == "email_connection_failed"


@pytest.mark.rf("RF-22")
@pytest.mark.parametrize("payload", [{}, {"to": ""}, {"to": "no-es-un-correo"}])
def test_email_test_requires_a_valid_recipient(configured_client, payload):
    response = configured_client.post("/api/v1/email-settings/test", payload, format="json")

    assert response.status_code == 400
    assert response["Content-Type"].startswith("application/problem+json")
