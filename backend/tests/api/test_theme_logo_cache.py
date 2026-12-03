"""El logo nunca queda en caché obsoleta: la URL cambia con cada logo y la respuesta se revalida (RF-24)."""
import io

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-24")]

PNG_1X1 = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c63f8cfc0f01f0005000201a5f2d2e9"
    "0000000049454e44ae426082"
)


@pytest.fixture
def auth_client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    client = APIClient()
    client.post("/api/v1/auth/login", {"username": "admin", "password": "secret-pass-123"}, format="json")
    return client


@pytest.fixture
def public_client(db):
    return APIClient()


def _upload(client):
    upload = io.BytesIO(PNG_1X1)
    upload.name = "logo.png"
    return client.post("/api/v1/assets", {"kind": "logo", "file": upload}, format="multipart").json()["id"]


def test_logo_url_changes_when_the_logo_changes(auth_client, public_client, storage_tmp):
    """Falla hoy: la URL del logo es siempre la misma, así que el navegador reutiliza la imagen vieja."""
    default_url = public_client.get("/api/v1/public/theme-settings").json()["logo_url"]

    asset_id = _upload(auth_client)
    auth_client.put("/api/v1/theme-settings", {"logo_asset_id": asset_id}, format="json")
    custom_url = public_client.get("/api/v1/public/theme-settings").json()["logo_url"]

    assert custom_url != default_url


def test_logo_responses_are_revalidated_never_immutable(auth_client, public_client, storage_tmp):
    """Falla hoy: el logo subido responde 'immutable' durante un año."""
    asset_id = _upload(auth_client)
    auth_client.put("/api/v1/theme-settings", {"logo_asset_id": asset_id}, format="json")

    response = public_client.get("/api/v1/public/theme-settings/logo")

    assert "immutable" not in response.get("Cache-Control", "")
    assert "no-cache" in response.get("Cache-Control", "")


def test_default_logo_response_is_revalidated(public_client):
    """Falla hoy: el logo por defecto se cachea 5 minutos con la misma URL."""
    response = public_client.get("/api/v1/public/theme-settings/logo")

    assert "no-cache" in response.get("Cache-Control", "")
