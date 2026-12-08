"""Endurecimiento de la verificación pública (RN-11.3, RN-11.5, RN-12.5)."""
import pytest
from django.core.cache import cache
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.views import APIView

from apps.api import timing
from apps.api.throttling import PublicDniThrottle

pytestmark = pytest.mark.django_db

DNI_URL = "/api/v1/public/verify?dni=12345678"
TOKEN_URL = "/api/v1/public/verify/no-existe"


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()


@pytest.fixture
def sleeps(monkeypatch):
    recorded: list[float] = []
    monkeypatch.setattr(timing.time, "sleep", recorded.append)
    monkeypatch.setattr(timing.time, "monotonic", lambda: 1000.0)
    return recorded


@pytest.mark.rf("RF-11")
def test_dni_throttle_key_does_not_contain_the_dni():
    request = APIView().initialize_request(APIRequestFactory().get(DNI_URL))

    key = PublicDniThrottle().get_cache_key(request, None)

    assert "12345678" not in key
    assert key == PublicDniThrottle().get_cache_key(request, None)


@pytest.mark.rf("RF-11")
@pytest.mark.parametrize(
    "url",
    [DNI_URL, TOKEN_URL, "/api/v1/public/certificates/no-existe/download"],
    ids=["dni", "token", "download"],
)
def test_public_lookup_waits_until_the_minimum_response_time(settings, sleeps, url):
    settings.PUBLIC_MIN_RESPONSE_MS = 100

    response = APIClient().get(url)

    assert response.status_code in (200, 404)
    assert sleeps == [pytest.approx(0.1)]


@pytest.mark.rf("RF-11")
def test_public_lookup_does_not_wait_when_disabled(settings, sleeps):
    settings.PUBLIC_MIN_RESPONSE_MS = 0

    APIClient().get(DNI_URL)

    assert sleeps == []


@pytest.mark.rf("RF-11")
def test_throttled_or_invalid_requests_are_not_delayed(settings, sleeps):
    settings.PUBLIC_MIN_RESPONSE_MS = 100
    client = APIClient()

    assert client.get("/api/v1/public/verify?dni=1").status_code == 400
    statuses = [client.get(DNI_URL).status_code for _ in range(4)]

    assert statuses[-1] == 429
    assert len(sleeps) == statuses.count(200)
