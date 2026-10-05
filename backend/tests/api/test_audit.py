"""API tests for audit logs and OpenAPI (RF-14, RF-17)."""
import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.persistence.models import AuditLog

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


def _make_log(action="certificate_issued", entity_type="Certificate", **kwargs):
    return AuditLog.objects.create(
        action=action, entity_type=entity_type, metadata={}, **kwargs
    )


def test_list_audit_logs(auth_client):
    _make_log()
    _make_log()
    response = auth_client.get("/api/v1/audit-logs")
    assert response.status_code == 200
    assert response.json()["count"] == 2


def test_list_audit_logs_filter_action(auth_client):
    _make_log(action="certificate_issued")
    _make_log(action="certificate_revoked")
    response = auth_client.get("/api/v1/audit-logs?action=certificate_issued")
    assert response.json()["count"] == 1
    assert response.json()["results"][0]["action"] == "certificate_issued"


def test_list_audit_logs_filter_date_range(auth_client):
    _make_log()
    response = auth_client.get(
        "/api/v1/audit-logs?from=2000-01-01T00:00:00Z&to=2999-01-01T00:00:00Z"
    )
    assert response.json()["count"] == 1


def test_openapi_schema_is_valid():
    call_command("spectacular", "--validate", "--fail-on-warn")


def test_requires_authentication(db):
    client = APIClient()
    assert client.get("/api/v1/audit-logs").status_code == 401
