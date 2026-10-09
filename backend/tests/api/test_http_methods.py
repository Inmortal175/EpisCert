"""Los ViewSets solo exponen los métodos del contrato oficial (T-095)."""
import uuid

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


def _random_id() -> str:
    return str(uuid.uuid4())


def test_put_certificate_type_returns_405(auth_client):
    response = auth_client.put(
        f"/api/v1/certificate-types/{_random_id()}",
        {"code": "X", "name": "X"},
        format="json",
    )
    assert response.status_code == 405


def test_delete_enrollment_returns_405(auth_client):
    response = auth_client.delete(f"/api/v1/enrollments/{_random_id()}")
    assert response.status_code == 405


def test_patch_enrollment_is_allowed(auth_client):
    # PATCH está permitido para editar la promoción (RF-03); 404 si no existe.
    response = auth_client.patch(
        f"/api/v1/enrollments/{_random_id()}", {}, format="json"
    )
    assert response.status_code == 404


def test_put_template_returns_405(auth_client):
    response = auth_client.put(
        f"/api/v1/templates/{_random_id()}",
        {"certificate_type_id": _random_id(), "name": "X", "active": True},
        format="json",
    )
    assert response.status_code == 405


def test_delete_template_returns_405(auth_client):
    response = auth_client.delete(f"/api/v1/templates/{_random_id()}")
    assert response.status_code == 405


def test_post_certificates_collection_returns_405(auth_client):
    response = auth_client.post("/api/v1/certificates", {}, format="json")
    assert response.status_code == 405


def test_delete_certificate_returns_405(auth_client):
    response = auth_client.delete(f"/api/v1/certificates/{_random_id()}")
    assert response.status_code == 405


def test_delete_audit_log_returns_405(auth_client):
    response = auth_client.delete(f"/api/v1/audit-logs/{_random_id()}")
    assert response.status_code == 405
