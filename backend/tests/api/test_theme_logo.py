"""Logo de la entidad: carga, reemplazo y logo por defecto siempre disponible (RF-24)."""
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


@pytest.fixture
def storage_tmp_root(storage_tmp):
    return storage_tmp


def _upload_logo(client, kind="logo"):
    upload = io.BytesIO(PNG_1X1)
    upload.name = "logo.png"
    return client.post("/api/v1/assets", {"kind": kind, "file": upload}, format="multipart")


def test_public_logo_without_upload_serves_default_svg(public_client):
    """Falla hoy: sin logo configurado responde 404."""
    response = public_client.get("/api/v1/public/theme-settings/logo")

    assert response.status_code == 200
    assert response["Content-Type"].startswith("image/svg+xml")


def test_public_theme_reports_default_logo_when_no_upload(public_client):
    """Falla hoy: logo_url es null cuando no hay logo."""
    body = public_client.get("/api/v1/public/theme-settings").json()

    assert body["logo_url"] is not None
    assert body["logo_is_default"] is True


def test_uploaded_logo_replaces_default(auth_client, public_client, storage_tmp_root):
    """Falla hoy: no existe el flujo de carga del logo en el tema."""
    created = _upload_logo(auth_client)
    assert created.status_code == 201

    response = auth_client.put(
        "/api/v1/theme-settings", {"logo_asset_id": created.json()["id"]}, format="json"
    )
    assert response.status_code == 200

    logo = public_client.get("/api/v1/public/theme-settings/logo")
    assert logo["Content-Type"].startswith("image/png")
    assert public_client.get("/api/v1/public/theme-settings").json()["logo_is_default"] is False


def test_clearing_logo_returns_to_default(auth_client, public_client, storage_tmp_root):
    """Falla hoy: al quitar el logo, el endpoint responde 404."""
    created = _upload_logo(auth_client)
    auth_client.put("/api/v1/theme-settings", {"logo_asset_id": created.json()["id"]}, format="json")

    auth_client.put("/api/v1/theme-settings", {"logo_asset_id": None}, format="json")

    logo = public_client.get("/api/v1/public/theme-settings/logo")
    assert logo.status_code == 200
    assert logo["Content-Type"].startswith("image/svg+xml")


def test_logo_must_be_a_logo_asset(auth_client, storage_tmp_root):
    """Falla hoy: se acepta cualquier activo como logo."""
    signature = _upload_logo(auth_client, kind="signature")

    response = auth_client.put(
        "/api/v1/theme-settings", {"logo_asset_id": signature.json()["id"]}, format="json"
    )

    assert response.status_code == 400


def _remove_stored_files(root):
    for path in root.rglob("*.png"):
        path.unlink()


def test_public_logo_falls_back_to_default_when_the_stored_file_is_missing(
    auth_client, public_client, storage_tmp_root
):
    """Un logo configurado cuyo archivo desapareció del disco no debe romper el login (antes: 500)."""
    created = _upload_logo(auth_client)
    auth_client.put("/api/v1/theme-settings", {"logo_asset_id": created.json()["id"]}, format="json")
    _remove_stored_files(storage_tmp_root)

    logo = public_client.get("/api/v1/public/theme-settings/logo")

    assert logo.status_code == 200
    assert logo["Content-Type"].startswith("image/svg+xml")


def test_asset_content_returns_404_when_the_stored_file_is_missing(auth_client, storage_tmp_root):
    """Antes: 500 con traza; el recurso existe en la base pero su archivo no (RNF de errores)."""
    created = _upload_logo(auth_client)
    _remove_stored_files(storage_tmp_root)

    response = auth_client.get(f"/api/v1/assets/{created.json()['id']}/content")

    assert response.status_code == 404
    assert response["Content-Type"].startswith("application/problem+json")
