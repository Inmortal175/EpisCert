"""Privacy contract tests for public endpoints (RNF-06, RF-20)."""
import pytest
from rest_framework.test import APIClient

from tests.integration._public_factories import make_certificate

pytestmark = pytest.mark.django_db

VERIFY_DNI_URL = "/api/v1/public/verify"
VERIFY_TOKEN_URL = "/api/v1/public/verify/{token}"

SUMMARY_FIELDS = {
    "certificate_type_name",
    "certificate_code",
    "issued_at",
    "status",
    "token",
}
VIEW_FIELDS = {
    "certificate_type_name",
    "issued_at",
    "status",
    "revoked_at",
    "revocation_reason",
    "order",
}


@pytest.fixture
def client():
    return APIClient()


def test_public_response_has_whitelist_fields(client):
    _certificate, token = make_certificate(dni="12345678", token="tok-a", revoked=True)

    summary = client.get(VERIFY_DNI_URL, {"dni": "12345678"}).json()["certificates"][0]
    view = client.get(VERIFY_TOKEN_URL.format(token=token.token)).json()

    assert set(summary) == SUMMARY_FIELDS
    assert set(view) == VIEW_FIELDS


def test_public_response_no_dni(client):
    _certificate, token = make_certificate(dni="12345678", token="tok-a")

    summary = client.get(VERIFY_DNI_URL, {"dni": "12345678"}).json()["certificates"][0]
    view = client.get(VERIFY_TOKEN_URL.format(token=token.token)).json()

    assert "dni" not in summary
    assert "dni" not in view


def test_public_response_no_full_name(client):
    _certificate, token = make_certificate(dni="12345678", token="tok-a")

    summary = client.get(VERIFY_DNI_URL, {"dni": "12345678"}).json()["certificates"][0]
    view = client.get(VERIFY_TOKEN_URL.format(token=token.token)).json()

    assert "full_name" not in summary
    assert "full_name" not in view


def test_public_response_no_row_data(client):
    _certificate, token = make_certificate(dni="12345678", token="tok-a")

    summary = client.get(VERIFY_DNI_URL, {"dni": "12345678"}).json()["certificates"][0]
    view = client.get(VERIFY_TOKEN_URL.format(token=token.token)).json()

    assert "row_data" not in summary
    assert "row_data" not in view


def test_public_response_no_data_snapshot(client):
    _certificate, token = make_certificate(dni="12345678", token="tok-a")

    summary = client.get(VERIFY_DNI_URL, {"dni": "12345678"}).json()["certificates"][0]
    view = client.get(VERIFY_TOKEN_URL.format(token=token.token)).json()

    assert "data_snapshot" not in summary
    assert "data_snapshot" not in view
