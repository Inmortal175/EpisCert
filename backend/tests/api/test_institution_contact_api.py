"""API de datos de contacto y vista previa del correo (RF-25, RN-25.12 a RN-25.14)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-25")]

CONTACT = {
    "entity_name": "Instituto Demo",
    "contact_email": "informes@demo.edu.pe",
    "contact_phone": "+51 66 312345",
    "website": "https://demo.edu.pe",
    "address": "Av. Central 100, Ayacucho",
    "certificate_email_subject": "Su certificado",
    "certificate_email_body": "Revise su certificado en {verification_url}",
}


@pytest.fixture
def auth_client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    client = APIClient()
    client.post("/api/v1/auth/login", {"username": "admin", "password": "secret-pass-123"}, format="json")
    return client


def test_get_contact_fields_default_to_blank(auth_client):
    body = auth_client.get("/api/v1/institution-settings").json()

    assert (body["contact_email"], body["contact_phone"], body["website"], body["address"]) == ("", "", "", "")


def test_put_contact_fields_persists_them(auth_client):
    response = auth_client.put("/api/v1/institution-settings", CONTACT, format="json")

    assert response.status_code == 200
    body = auth_client.get("/api/v1/institution-settings").json()
    assert body["contact_email"] == "informes@demo.edu.pe"
    assert body["website"] == "https://demo.edu.pe"


def test_put_invalid_website_returns_problem_400(auth_client):
    response = auth_client.put(
        "/api/v1/institution-settings", {**CONTACT, "website": "demo.edu.pe"}, format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "website_invalid"


def test_preview_returns_html_with_draft_contact_data(auth_client):
    response = auth_client.post("/api/v1/institution-settings/preview", CONTACT, format="json")

    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/html")
    html = response.content.decode()
    assert 'href="mailto:informes@demo.edu.pe"' in html
    assert "Av. Central 100, Ayacucho" in html
    assert "Verificar certificado" in html


def test_preview_does_not_persist_the_draft(auth_client):
    auth_client.post("/api/v1/institution-settings/preview", CONTACT, format="json")

    body = auth_client.get("/api/v1/institution-settings").json()
    assert body["contact_email"] == ""
    assert body["entity_name"] == ""


def test_preview_with_invalid_draft_returns_problem_400(auth_client):
    response = auth_client.post(
        "/api/v1/institution-settings/preview", {**CONTACT, "contact_email": "no-es-correo"}, format="json",
    )

    assert response.status_code == 400
    assert response["Content-Type"].startswith("application/problem+json")
    assert response.json()["code"] == "contact_email_invalid"


def test_preview_requires_authentication():
    response = APIClient().post("/api/v1/institution-settings/preview", CONTACT, format="json")

    assert response.status_code in (401, 403)
