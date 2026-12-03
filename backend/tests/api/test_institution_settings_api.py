"""API de identidad institucional (RF-25, RN-25.7 y RN-25.9)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-25")]


@pytest.fixture
def auth_client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    client = APIClient()
    client.post("/api/v1/auth/login", {"username": "admin", "password": "secret-pass-123"}, format="json")
    return client


def test_get_institution_settings_defaults_are_neutral(auth_client):
    body = auth_client.get("/api/v1/institution-settings").json()
    assert body["entity_name"] == ""
    assert "UNSCH" not in str(body)


def test_put_institution_settings_persists_and_is_public(auth_client):
    response = auth_client.put(
        "/api/v1/institution-settings",
        {"entity_name": "Instituto Demo", "pdf_author": "Instituto Demo",
         "certificate_email_subject": "Su certificado",
         "certificate_email_body": "Revise su certificado en {verification_url}"},
        format="json",
    )
    assert response.status_code == 200
    public = APIClient().get("/api/v1/public/institution-settings").json()
    assert public == {"entity_name": "Instituto Demo"}


def test_put_institution_settings_invalid_subject_returns_problem_400(auth_client):
    response = auth_client.put(
        "/api/v1/institution-settings",
        {"certificate_email_subject": "Hola\r\nBcc: x@example.com",
         "certificate_email_body": "{verification_url}"},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["code"] == "email_subject_invalid_characters"
