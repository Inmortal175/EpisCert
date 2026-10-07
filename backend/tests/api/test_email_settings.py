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
