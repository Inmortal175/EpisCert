"""Conditional PDF downloads with ETag / 304 (RF-15, RN-15.6, ADR-026).

Both downloads (public by token and admin by id) expose the PDF hash as a
strong ETag and force revalidation (`private, no-cache`). A matching
`If-None-Match` answers 304 without reading the storage, while the public
request is still validated, counted and audited (RN-15.3, RNF-25).
"""
from datetime import UTC, datetime

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.application.registry import get_repository
from apps.persistence.models import AuditLog, Certificate, VerificationToken
from tests.integration._public_factories import make_certificate

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-15")]

PUBLIC_URL = "/api/v1/public/certificates/{token}/download"
ADMIN_URL = "/api/v1/certificates/{id}/download"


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


def _store_pdf(certificate) -> None:
    storage = get_repository("storage")
    certificate.pdf_uri = storage.save(
        b"%PDF-1.4 etag", f"certificates/{certificate.id}.pdf"
    )
    certificate.save(update_fields=["pdf_uri"])


def _forbid_storage_reads(monkeypatch) -> None:
    def _fail(uri):
        raise AssertionError(f"storage.get no debe llamarse en un 304: {uri}")

    monkeypatch.setattr(get_repository("storage"), "get", _fail)


def test_public_download_when_served_sets_strong_etag_from_pdf_hash(storage_tmp):
    certificate, token = make_certificate(token="tok-etag-1")
    _store_pdf(certificate)

    response = APIClient().get(PUBLIC_URL.format(token=token.token))

    assert response.status_code == 200
    assert response["ETag"] == f'"{certificate.pdf_sha256}"'
    assert response["Cache-Control"] == "private, no-cache"


def test_public_download_when_etag_matches_returns_304_without_reading_storage(
    storage_tmp, monkeypatch
):
    certificate, token = make_certificate(token="tok-etag-2")
    _store_pdf(certificate)
    _forbid_storage_reads(monkeypatch)

    response = APIClient().get(
        PUBLIC_URL.format(token=token.token),
        HTTP_IF_NONE_MATCH=f'"{certificate.pdf_sha256}"',
    )

    assert response.status_code == 304
    assert response.content == b""
    assert response["ETag"] == f'"{certificate.pdf_sha256}"'


def test_public_download_when_304_still_counts_scan_and_audits(storage_tmp):
    certificate, token = make_certificate(token="tok-etag-3")
    _store_pdf(certificate)
    audits_before = AuditLog.objects.count()

    response = APIClient().get(
        PUBLIC_URL.format(token=token.token),
        HTTP_IF_NONE_MATCH=f'"{certificate.pdf_sha256}"',
    )

    assert response.status_code == 304
    assert VerificationToken.objects.get(pk=token.pk).scan_count == 1
    assert AuditLog.objects.count() == audits_before + 1


def test_public_download_when_etag_is_stale_returns_200_with_pdf(storage_tmp):
    certificate, token = make_certificate(token="tok-etag-4")
    _store_pdf(certificate)

    response = APIClient().get(
        PUBLIC_URL.format(token=token.token),
        HTTP_IF_NONE_MATCH='"' + "f" * 64 + '"',
    )

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")


def test_public_download_when_token_invalid_ignores_etag_and_returns_404(storage_tmp):
    response = APIClient().get(
        PUBLIC_URL.format(token="does-not-exist"),
        HTTP_IF_NONE_MATCH='"' + "1" * 64 + '"',
    )

    assert response.status_code == 404


def test_admin_download_when_served_sets_strong_etag_from_pdf_hash(
    auth_client, storage_tmp
):
    certificate, _ = make_certificate(token="tok-etag-5")
    _store_pdf(certificate)

    response = auth_client.get(ADMIN_URL.format(id=certificate.id))

    assert response.status_code == 200
    assert response["ETag"] == f'"{certificate.pdf_sha256}"'
    assert response["Cache-Control"] == "private, no-cache"


def test_admin_download_when_etag_matches_returns_304_without_reading_storage(
    auth_client, storage_tmp, monkeypatch
):
    certificate, _ = make_certificate(token="tok-etag-6")
    _store_pdf(certificate)
    _forbid_storage_reads(monkeypatch)

    response = auth_client.get(
        ADMIN_URL.format(id=certificate.id),
        HTTP_IF_NONE_MATCH=f'"{certificate.pdf_sha256}"',
    )

    assert response.status_code == 304
    assert response.content == b""


@pytest.mark.parametrize(
    "header_template",
    ['W/"{sha}"', '"{other}", "{sha}"', '"{other}",W/"{sha}"', "*"],
)
def test_public_download_when_if_none_match_uses_weak_or_list_returns_304(
    storage_tmp, header_template
):
    certificate, token = make_certificate(token="tok-etag-7")
    _store_pdf(certificate)
    header = header_template.format(sha=certificate.pdf_sha256, other="e" * 64)

    response = APIClient().get(
        PUBLIC_URL.format(token=token.token), HTTP_IF_NONE_MATCH=header
    )

    assert response.status_code == 304
    assert response["Cache-Control"] == "private, no-cache"


def test_public_download_when_revoked_and_etag_matches_returns_304(storage_tmp):
    certificate, token = make_certificate(token="tok-etag-8", revoked=True)
    _store_pdf(certificate)

    response = APIClient().get(
        PUBLIC_URL.format(token=token.token),
        HTTP_IF_NONE_MATCH=f'"{certificate.pdf_sha256}"',
    )

    assert response.status_code == 304


def test_public_download_when_token_expired_ignores_etag_and_returns_410(storage_tmp):
    certificate, token = make_certificate(
        token="tok-etag-9", expires_at=datetime(2020, 1, 1, tzinfo=UTC)
    )
    _store_pdf(certificate)

    response = APIClient().get(
        PUBLIC_URL.format(token=token.token),
        HTTP_IF_NONE_MATCH=f'"{certificate.pdf_sha256}"',
    )

    assert response.status_code == 410


def test_admin_download_when_pdf_hash_missing_serves_pdf_without_etag(
    auth_client, storage_tmp
):
    certificate, _ = make_certificate(token="tok-etag-10")
    _store_pdf(certificate)
    Certificate.objects.filter(pk=certificate.pk).update(pdf_sha256="")

    response = auth_client.get(
        ADMIN_URL.format(id=certificate.id), HTTP_IF_NONE_MATCH="*"
    )

    assert response.status_code == 200
    assert "ETag" not in response
