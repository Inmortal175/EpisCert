"""Integration tests for public certificate download by token (RF-15, RN-15.3).

The interested party must be able to view/download their certificate without
an admin session, presenting only the opaque QR token. Revoked certificates
are still downloadable (v1 has no watermark); the verification page shows the
revoked status (RN-15.5).
"""
import pytest
from rest_framework.test import APIClient

from apps.application.registry import get_repository
from tests.integration._public_factories import make_certificate

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-15")]

DOWNLOAD_URL = "/api/v1/public/certificates/{token}/download"


@pytest.fixture
def client():
    return APIClient()


def _store_pdf(certificate) -> None:
    storage = get_repository("storage")
    uri = storage.save(
        b"%PDF-1.4 public-download", f"certificates/{certificate.id}.pdf"
    )
    certificate.pdf_uri = uri
    certificate.save(update_fields=["pdf_uri"])


def test_public_download_returns_pdf_with_valid_token(client, storage_tmp):
    certificate, token = make_certificate(name="Curso Python", token="tok-dl")
    _store_pdf(certificate)

    response = client.get(DOWNLOAD_URL.format(token=token.token))

    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")
    assert "attachment" in response["Content-Disposition"]


def test_public_download_requires_no_authentication(client, storage_tmp):
    certificate, token = make_certificate(token="tok-dl-anon")
    _store_pdf(certificate)

    assert client.get(DOWNLOAD_URL.format(token=token.token)).status_code == 200


def test_public_download_invalid_token_returns_404(client, storage_tmp):
    response = client.get(DOWNLOAD_URL.format(token="does-not-exist"))

    assert response.status_code == 404
    assert response.json()["code"] == "token_not_found"


def test_public_download_revoked_certificate_is_allowed(client, storage_tmp):
    certificate, token = make_certificate(token="tok-dl-rev", revoked=True)
    _store_pdf(certificate)

    response = client.get(DOWNLOAD_URL.format(token=token.token))

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")
