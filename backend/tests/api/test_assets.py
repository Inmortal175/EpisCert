"""API tests for image assets (RF-06, T-096/T-098)."""
import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.persistence.models import Asset

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.rf("RF-06"),
    pytest.mark.rnf("RNF-32"),
]

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"fake-png-body"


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


def _upload(client, *, kind="signature", content=PNG_BYTES, name="firma.png"):
    upload = SimpleUploadedFile(name, content, content_type="image/png")
    return client.post(
        "/api/v1/assets", {"kind": kind, "file": upload}, format="multipart"
    )


def test_create_asset_stores_image(auth_client, storage_tmp):
    response = _upload(auth_client)
    assert response.status_code == 201
    body = response.json()
    assert body["kind"] == "signature"
    assert body["mime"] == "image/png"
    assert body["url"] == f"/api/v1/assets/{body['id']}/content"
    assert Asset.objects.count() == 1


def test_create_asset_rejects_non_image(auth_client, storage_tmp):
    response = _upload(auth_client, content=b"# not an image", name="fake.png")
    assert response.status_code == 400
    assert Asset.objects.count() == 0


def test_list_assets_filters_by_kind(auth_client, storage_tmp):
    _upload(auth_client, kind="signature")
    _upload(auth_client, kind="seal", name="sello.png")
    response = auth_client.get("/api/v1/assets?kind=seal")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["kind"] == "seal"


def test_content_serves_stored_bytes(auth_client, storage_tmp):
    asset_id = _upload(auth_client).json()["id"]
    response = auth_client.get(f"/api/v1/assets/{asset_id}/content")
    assert response.status_code == 200
    assert response["Content-Type"] == "image/png"
    assert response.content == PNG_BYTES


def test_assets_require_authentication(db):
    client = APIClient()
    assert client.get("/api/v1/assets").status_code == 401


def test_ensure_qr_asset_creates_singleton(auth_client, storage_tmp):
    first = auth_client.post("/api/v1/assets/qr")
    assert first.status_code == 201
    assert first.json()["kind"] == "qr"

    second = auth_client.post("/api/v1/assets/qr")
    assert second.status_code in (200, 201)
    assert second.json()["id"] == first.json()["id"]
    assert Asset.objects.filter(kind="qr").count() == 1
