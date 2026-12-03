"""La contraseña SMTP se guarda cifrada y la API indica si hay una guardada (RF-22, RNF-40)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.persistence.models import EmailSettings

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-22"), pytest.mark.rnf("RNF-40")]


@pytest.fixture
def auth_client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    client = APIClient()
    client.post("/api/v1/auth/login", {"username": "admin", "password": "secret-pass-123"}, format="json")
    return client


def test_put_with_password_stores_encrypted_and_reports_password_set(auth_client):
    """Falla hoy: la respuesta no incluye password_set."""
    response = auth_client.put(
        "/api/v1/email-settings",
        {"host": "smtp.gmail.com", "port": 587, "username": "u@example.com",
         "password": "app-pass-123", "from_email": "u@example.com", "use_tls": True},
        format="json",
    )

    assert response.status_code == 200
    assert response.json()["password_set"] is True
    stored = EmailSettings.objects.get(id=1)
    assert stored.password_encrypted and stored.password_encrypted != "app-pass-123"
    assert stored.password == "app-pass-123"


def test_put_without_password_keeps_the_stored_password(auth_client):
    """Falla hoy: no existe password_set en la respuesta."""
    auth_client.put(
        "/api/v1/email-settings",
        {"host": "smtp.gmail.com", "port": 587, "username": "u@example.com",
         "password": "app-pass-123", "from_email": "u@example.com", "use_tls": True},
        format="json",
    )
    response = auth_client.put(
        "/api/v1/email-settings", {"from_name": "Nuevo nombre"}, format="json",
    )

    assert response.json()["password_set"] is True
    assert EmailSettings.objects.get(id=1).password == "app-pass-123"


def test_get_reports_no_password_before_saving(auth_client):
    """Falla hoy: no existe password_set en la respuesta."""
    response = auth_client.get("/api/v1/email-settings")

    assert response.json()["password_set"] is False
