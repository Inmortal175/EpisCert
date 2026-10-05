"""API auth tests (ADR-009/010, RNF-30)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _reset_axes():
    from axes.utils import reset

    reset()
    yield
    reset()


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user(
        username="admin", password="secret-pass-123"
    )


@pytest.fixture
def client():
    return APIClient()


def _login(client, username="admin", password="secret-pass-123"):
    return client.post(
        "/api/v1/auth/login",
        {"username": username, "password": password},
        format="json",
    )


def test_login_success_sets_httponly_cookies(client, user):
    response = _login(client)
    assert response.status_code == 200
    access = response.cookies["access_token"]
    refresh = response.cookies["refresh_token"]
    assert access["httponly"] and refresh["httponly"]
    assert access["samesite"] == "Strict"
    assert refresh["samesite"] == "Strict"


def test_login_wrong_password_returns_problem_json(client, user):
    response = _login(client, password="wrong")
    assert response.status_code == 401
    assert response["Content-Type"] == "application/problem+json"
    assert response.json()["code"] == "not_authenticated"


def test_me_requires_authentication(client, user):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_me_returns_user_with_cookie(client, user):
    _login(client)
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200
    assert response.json()["username"] == "admin"


def test_refresh_returns_new_access(client, user):
    _login(client)
    response = client.post("/api/v1/auth/refresh", {}, format="json")
    assert response.status_code == 200
    assert "access" in response.json()


def test_logout_clears_cookies(client, user):
    _login(client)
    response = client.post("/api/v1/auth/logout", {}, format="json")
    assert response.status_code == 204


def test_lockout_after_failed_attempts(client, user):
    for _ in range(5):
        _login(client, password="wrong")
    response = _login(client, password="wrong")
    assert response.status_code == 403
    assert response.json()["code"] == "account_locked"
