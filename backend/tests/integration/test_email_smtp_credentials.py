"""Uso de las credenciales SMTP guardadas — RF-22, RN-22.11, RNF-40.

El envío (de prueba y de certificados) debe abrir la conexión SMTP con la
configuración persistida en `EmailSettings`, no con `EMAIL_HOST` global.
Se observa el punto de creación de la conexión (`get_connection`), que es
el borde con el servidor SMTP; la base de datos es real.
"""
from unittest import mock

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.infrastructure.email.gmail_sender import GmailSmtpSender

from ._email_factories import configure_email_settings

pytestmark = pytest.mark.django_db

EXPECTED_SMTP = {
    "host": "smtp.gmail.com",
    "port": 587,
    "username": "sender@example.com",
    "password": "app-password",
    "use_tls": True,
}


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


@pytest.mark.rf("RF-22")
def test_send_test_email_with_saved_config_uses_saved_smtp_credentials(auth_client):
    configure_email_settings()

    with mock.patch("apps.infrastructure.email.smtp.get_connection") as connection:
        response = auth_client.post(
            "/api/v1/email-settings/test",
            {"to": "real@example.com"},
            format="json",
        )

    assert response.status_code == 200
    connection.assert_called_once()
    assert connection.call_args.kwargs.items() >= EXPECTED_SMTP.items()


@pytest.mark.rf("RF-22")
def test_send_certificate_email_with_saved_config_uses_saved_smtp_credentials():
    configure_email_settings()

    with mock.patch("apps.infrastructure.email.smtp.get_connection") as connection:
        GmailSmtpSender().send(
            to="participant@example.com",
            subject="Tu certificado está disponible",
            body="enlace",
        )

    connection.assert_called_once()
    assert connection.call_args.kwargs.items() >= EXPECTED_SMTP.items()
