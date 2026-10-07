"""API tests for certificate-types and field definitions (RF-01, RF-02)."""
import re
from datetime import date

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.persistence.models import CertificateType, FieldDefinition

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


def _create_type(client, name="Python", **extra):
    return client.post(
        "/api/v1/certificate-types",
        {"name": name, **extra},
        format="json",
    )


def test_requires_authentication(db):
    client = APIClient()
    assert client.get("/api/v1/certificate-types").status_code == 401


def test_list_certificate_types(auth_client):
    CertificateType.objects.create(code="PY", name="Python")
    CertificateType.objects.create(code="JAVA", name="Java")
    response = auth_client.get("/api/v1/certificate-types")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert len(body["results"]) == 2
    assert body["page"] == 1
    assert body["page_size"] == 20


def test_list_certificate_types_filter_active(auth_client):
    CertificateType.objects.create(code="PY", name="Python", active=True)
    CertificateType.objects.create(code="OLD", name="Old", active=False)
    response = auth_client.get("/api/v1/certificate-types?active=false")
    assert response.json()["count"] == 1
    assert response.json()["results"][0]["code"] == "OLD"


def test_create_certificate_type(auth_client):
    response = _create_type(auth_client)
    assert response.status_code == 201
    assert "id" in response.json()
    assert re.match(r"^CT-\d{4}-\d{4}$", response.json()["code"])


def test_create_certificate_type_generates_code(auth_client):
    response = auth_client.post(
        "/api/v1/certificate-types", {"name": "Python"}, format="json"
    )
    assert response.status_code == 201
    code = response.json()["code"]
    assert re.match(r"^CT-\d{4}-\d{4}$", code)
    assert code.split("-")[1] == str(date.today().year)


def test_create_certificate_type_ignores_client_code(auth_client):
    response = auth_client.post(
        "/api/v1/certificate-types",
        {"name": "Python", "code": "FOO"},
        format="json",
    )
    assert response.status_code == 201
    code = response.json()["code"]
    assert code != "FOO"
    assert re.match(r"^CT-\d{4}-\d{4}$", code)


def test_certificate_type_code_immutable(auth_client):
    certificate_type = CertificateType.objects.create(
        code="CT-2024-0001", name="Python"
    )
    response = auth_client.patch(
        f"/api/v1/certificate-types/{certificate_type.id}",
        {"name": "Python 2025", "code": "HACKED"},
        format="json",
    )
    assert response.status_code == 200
    certificate_type.refresh_from_db()
    assert certificate_type.code == "CT-2024-0001"


def test_retrieve_certificate_type(auth_client):
    certificate_type = CertificateType.objects.create(code="PY", name="Python")
    response = auth_client.get(f"/api/v1/certificate-types/{certificate_type.id}")
    assert response.status_code == 200
    assert response.json()["id"] == str(certificate_type.id)


def test_patch_certificate_type(auth_client):
    certificate_type = CertificateType.objects.create(code="PY", name="Python")
    response = auth_client.patch(
        f"/api/v1/certificate-types/{certificate_type.id}",
        {"name": "Python 2025"},
        format="json",
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Python 2025"


def test_delete_deactivates_certificate_type(auth_client):
    certificate_type = CertificateType.objects.create(code="PY", name="Python")
    response = auth_client.delete(f"/api/v1/certificate-types/{certificate_type.id}")
    assert response.status_code == 204
    certificate_type.refresh_from_db()
    assert certificate_type.active is False


def test_list_fields_of_certificate_type(auth_client):
    certificate_type = CertificateType.objects.create(code="PY", name="Python")
    FieldDefinition.objects.create(
        certificate_type=certificate_type,
        key="nombre",
        label="Nombre",
        source="person",
        source_path="full_name",
        data_type="text",
        required=True,
    )
    response = auth_client.get(
        f"/api/v1/certificate-types/{certificate_type.id}/fields"
    )
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["key"] == "nombre"


def test_create_field_definition(auth_client):
    certificate_type = CertificateType.objects.create(code="PY", name="Python")
    response = auth_client.post(
        f"/api/v1/certificate-types/{certificate_type.id}/fields",
        {
            "key": "nota",
            "label": "Nota",
            "source": "enrollment",
            "source_path": "nota",
            "data_type": "number",
            "required": True,
        },
        format="json",
    )
    assert response.status_code == 201
    assert response.json()["key"] == "nota"


def test_create_field_definition_duplicate_key_returns_409(auth_client):
    certificate_type = CertificateType.objects.create(code="PY", name="Python")
    FieldDefinition.objects.create(
        certificate_type=certificate_type,
        key="nombre",
        label="Nombre",
        source="person",
        source_path="full_name",
        data_type="text",
    )
    response = auth_client.post(
        f"/api/v1/certificate-types/{certificate_type.id}/fields",
        {
            "key": "nombre",
            "label": "Nombre",
            "source": "person",
            "source_path": "full_name",
            "data_type": "text",
        },
        format="json",
    )
    assert response.status_code == 409
    assert response.json()["code"] == "duplicate_field_key"


def test_create_field_definition_invalid_source_returns_400(auth_client):
    certificate_type = CertificateType.objects.create(code="PY", name="Python")
    response = auth_client.post(
        f"/api/v1/certificate-types/{certificate_type.id}/fields",
        {"key": "x", "label": "X", "source": "invalid", "data_type": "text"},
        format="json",
    )
    assert response.status_code == 400
