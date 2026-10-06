"""Rate limiting tests for public endpoints (RF-20, RNF-08, ADR-011)."""
import pytest
from rest_framework.test import APIClient

from apps.persistence.models import AuditLog
from tests.integration._public_factories import make_certificate, make_person

pytestmark = pytest.mark.django_db

VERIFY_DNI_URL = "/api/v1/public/verify"
VERIFY_TOKEN_URL = "/api/v1/public/verify/{token}"

# config/settings/test.py: public_ip=3/min, public_dni=2/min.
IP_LIMIT = 3
DNI_LIMIT = 2


@pytest.fixture
def client():
    return APIClient()


def test_rate_limit_headers_present(client):
    make_person(dni="12345678")

    response = client.get(VERIFY_DNI_URL, {"dni": "12345678"})

    assert response.status_code == 200
    assert response["X-RateLimit-Limit"] == str(DNI_LIMIT)
    assert response["X-RateLimit-Remaining"] == "1"
    assert response["X-RateLimit-Reset"].isdigit()


def test_rate_limit_exceeded_returns_429(client):
    for index in range(IP_LIMIT):
        make_person(dni=f"1000000{index}")
        client.get(VERIFY_DNI_URL, {"dni": f"1000000{index}"})

    make_person(dni="10000003")
    response = client.get(VERIFY_DNI_URL, {"dni": "10000003"})

    assert response.status_code == 429
    assert response.json()["code"] == "throttled"


def test_rate_limit_records_audit_log(client):
    for index in range(IP_LIMIT):
        client.get(VERIFY_DNI_URL, {"dni": f"2000000{index}"})
    client.get(VERIFY_DNI_URL, {"dni": "20000003"})

    log = AuditLog.objects.filter(action="verify_rate_limited").last()
    assert log is not None
    assert log.metadata["result"] == "rate_limited"
    assert "endpoint" in log.metadata


def test_retry_after_header(client):
    for index in range(IP_LIMIT):
        client.get(VERIFY_DNI_URL, {"dni": f"3000000{index}"})
    response = client.get(VERIFY_DNI_URL, {"dni": "30000003"})

    assert response.status_code == 429
    assert int(response["Retry-After"]) >= 1


def test_rate_limit_by_ip(client):
    # Distinct DNIs: only the per-IP budget can block.
    for index in range(IP_LIMIT):
        response = client.get(VERIFY_DNI_URL, {"dni": f"4000000{index}"})
        assert response.status_code == 200

    blocked = client.get(VERIFY_DNI_URL, {"dni": "40000003"})
    assert blocked.status_code == 429


def test_rate_limit_by_dni(client):
    make_person(dni="50000000")
    for _ in range(DNI_LIMIT):
        assert client.get(VERIFY_DNI_URL, {"dni": "50000000"}).status_code == 200

    blocked = client.get(VERIFY_DNI_URL, {"dni": "50000000"})
    assert blocked.status_code == 429


def test_token_endpoint_rate_limited_by_ip(client):
    _certificate, token = make_certificate(token="tok-a")
    url = VERIFY_TOKEN_URL.format(token=token.token)

    for _ in range(IP_LIMIT):
        assert client.get(url).status_code == 200
    assert client.get(url).status_code == 429
