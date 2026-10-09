"""API tests for email logs (RF-22, T-115)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.persistence.models import EmailLog

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.rf("RF-22"),
    pytest.mark.rnf("RNF-41"),
]


@pytest.fixture
def auth_client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    client = APIClient()
    client.post(
        "/api/v1/auth/login",
        {"username": "admin", "password": "secret-pass-123"},
        format="json",
    )
    return client


def test_list_email_logs(auth_client):
    EmailLog.objects.create(status="sent", email="a@example.com")
    EmailLog.objects.create(status="error", email="b@example.com", error="boom")
    response = auth_client.get("/api/v1/email-logs")
    assert response.status_code == 200
    assert response.json()["count"] == 2


def test_list_email_logs_filters_by_status(auth_client):
    EmailLog.objects.create(status="sent", email="a@example.com")
    EmailLog.objects.create(status="error", email="b@example.com", error="boom")
    response = auth_client.get("/api/v1/email-logs?status=error")
    assert response.json()["count"] == 1
    assert response.json()["results"][0]["status"] == "error"


def test_email_logs_require_authentication(db):
    assert APIClient().get("/api/v1/email-logs").status_code == 401
