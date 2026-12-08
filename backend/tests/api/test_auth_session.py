"""Duración y revocación de la sesión del administrador (RF-19, ADR-010)."""
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.state import token_backend
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import aware_utcnow

from apps.persistence.models import AuditLog

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-19")]

PASSWORD = "secret-pass-123"
HOUR = 3600


@pytest.fixture(autouse=True)
def _reset_axes():
    from axes.utils import reset

    reset()
    yield
    reset()


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user(username="admin", password=PASSWORD)


def _login() -> tuple[APIClient, str, str]:
    client = APIClient()
    response = client.post(
        "/api/v1/auth/login", {"username": "admin", "password": PASSWORD}, format="json"
    )
    assert response.status_code == 200
    return client, response.json()["access"], response.json()["refresh"]


def _me(access: str) -> int:
    """Usa un access copiado, sin cookies (como lo haría un atacante)."""
    return APIClient().get("/api/v1/auth/me", HTTP_AUTHORIZATION=f"Bearer {access}").status_code


def _refresh(raw: str):
    return APIClient().post("/api/v1/auth/refresh", {"refresh": raw}, format="json")


def _claims(raw: str) -> dict:
    return token_backend.decode(raw, verify=True)


def test_login_issues_access_30_min_and_session_12_hours(user):
    client = APIClient()
    response = client.post(
        "/api/v1/auth/login", {"username": "admin", "password": PASSWORD}, format="json"
    )
    access = _claims(response.json()["access"])
    refresh = _claims(response.json()["refresh"])

    assert access["exp"] - access["iat"] == pytest.approx(HOUR / 2, abs=2)
    assert refresh["exp"] - refresh["iat"] == pytest.approx(12 * HOUR, abs=2)
    assert response.cookies["access_token"]["max-age"] == HOUR / 2
    assert response.cookies["refresh_token"]["max-age"] == pytest.approx(12 * HOUR, abs=5)


def test_rotation_does_not_extend_the_session(user, monkeypatch):
    earlier = aware_utcnow() - timedelta(hours=1)
    with monkeypatch.context() as patch:
        patch.setattr("rest_framework_simplejwt.tokens.aware_utcnow", lambda: earlier)
        _client, _access, refresh = _login()

    rotated = _refresh(refresh).json()["refresh"]

    assert rotated != refresh
    assert _claims(rotated)["exp"] == _claims(refresh)["exp"]


def test_access_never_outlives_the_session(user):
    from apps.api.tokens import access_for

    refresh = RefreshToken.for_user(user)
    refresh["exp"] = refresh["exp"] - 12 * HOUR + 60  # sesión que termina en 1 min

    assert access_for(refresh)["exp"] == refresh["exp"]


def test_after_logout_copied_tokens_are_rejected(user):
    client, access, refresh = _login()
    assert _me(access) == 200

    assert client.post("/api/v1/auth/logout", {}, format="json").status_code == 204

    assert _me(access) == 401
    assert _refresh(refresh).status_code == 401


def test_logout_also_revokes_tokens_issued_before_a_rotation(user):
    client, first_access, _refresh_token = _login()
    assert client.post("/api/v1/auth/refresh", {}, format="json").status_code == 200

    client.post("/api/v1/auth/logout", {}, format="json")

    assert _me(first_access) == 401


def test_logout_keeps_other_sessions_alive(user):
    client, _access, _token = _login()
    _other, other_access, _other_refresh = _login()

    client.post("/api/v1/auth/logout", {}, format="json")

    assert _me(other_access) == 200


def test_reusing_a_rotated_refresh_revokes_every_session(user):
    _client, _access, refresh = _login()
    _other, other_access, _other_refresh = _login()
    renewed = _refresh(refresh).json()

    assert _refresh(refresh).status_code == 401

    assert _me(renewed["access"]) == 401
    assert _refresh(renewed["refresh"]).status_code == 401
    assert _me(other_access) == 401
    assert AuditLog.objects.filter(action="refresh_reuse_detected").count() == 1


def test_password_change_invalidates_access_and_refresh(user):
    _client, access, refresh = _login()

    user.set_password("another-pass-456")
    user.save()

    assert _me(access) == 401
    assert _refresh(refresh).status_code == 401


def test_token_without_session_id_is_rejected(user):
    assert _me(str(RefreshToken.for_user(user).access_token)) == 401


def test_login_works_with_a_revoked_cookie_still_in_the_browser(user):
    client, access, _token = _login()
    client.post("/api/v1/auth/logout", {}, format="json")
    client.cookies["access_token"] = access

    response = client.post(
        "/api/v1/auth/login", {"username": "admin", "password": PASSWORD}, format="json"
    )

    assert response.status_code == 200


def test_refresh_without_token_returns_401(user):
    assert APIClient().post("/api/v1/auth/refresh", {}, format="json").status_code == 401
