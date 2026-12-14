"""La API usa el almacenamiento configurado, no el disco local (ADR-006, despliegue sin disco)."""
import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.application.registry import get_repository, register_repository
from apps.persistence.models import Asset, ThemeSettings

pytestmark = [pytest.mark.django_db, pytest.mark.rnf("RNF-14")]

PNG = b"\x89PNG\r\n\x1a\n" + b"cuerpo-png"


class MemoryStorage:
    """Almacenamiento en memoria con URI propia: si algo lo ignora, se nota."""

    def __init__(self):
        self.objects: dict[str, bytes] = {}

    def save(self, data, key):
        uri = f"mem://{key}"
        self.objects[uri] = data
        return uri

    def get(self, uri):
        try:
            return self.objects[uri]
        except KeyError as exc:
            raise FileNotFoundError(uri) from exc

    def delete(self, uri):
        self.objects.pop(uri, None)

    def exists(self, uri):
        return uri in self.objects


@pytest.fixture
def memory(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    settings.STORAGE_ROOT = str(tmp_path)
    previous = get_repository("storage")
    storage = MemoryStorage()
    register_repository("storage", storage)
    yield storage
    register_repository("storage", previous)


@pytest.fixture
def client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    api = APIClient()
    api.post("/api/v1/auth/login", {"username": "admin", "password": "secret-pass-123"}, format="json")
    return api


def test_uploaded_assets_go_to_the_configured_storage_and_are_served_from_it(client, memory, tmp_path):
    response = client.post(
        "/api/v1/assets",
        {"file": SimpleUploadedFile("firma.png", PNG, content_type="image/png"), "kind": "signature"},
        format="multipart",
    )
    assert response.status_code == 201
    asset = Asset.objects.get()
    assert asset.uri.startswith("mem://")
    assert memory.objects[asset.uri] == PNG
    assert client.get(f"/api/v1/assets/{asset.id}/content").content == PNG
    assert list(tmp_path.rglob("*.png")) == []  # nada en el disco local


def test_the_qr_placeholder_goes_to_the_configured_storage(client, memory, tmp_path):
    assert client.post("/api/v1/assets/qr").status_code == 201
    assert Asset.objects.get(kind="qr").uri.startswith("mem://")
    assert list(tmp_path.rglob("*.png")) == []


def test_the_public_logo_is_read_from_the_configured_storage(db, memory):
    uri = memory.save(PNG, "assets/logo/x.png")
    asset = Asset.objects.create(kind="logo", uri=uri, sha256="0" * 64, mime="image/png")
    ThemeSettings.objects.create(id=1, logo_asset=asset)
    response = APIClient().get("/api/v1/public/theme-settings/logo")
    assert response.status_code == 200 and response.content == PNG
