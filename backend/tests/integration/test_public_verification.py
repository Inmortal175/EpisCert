"""Integration tests for public verification endpoints (RF-11, RF-12, RF-20)."""
import time
from datetime import UTC, datetime, timedelta

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.persistence.models import AuditLog
from tests.integration._public_factories import add_certificate, make_certificate, make_person

pytestmark = pytest.mark.django_db

VERIFY_DNI_URL = "/api/v1/public/verify"
VERIFY_TOKEN_URL = "/api/v1/public/verify/{token}"

FORBIDDEN_FIELDS = {"dni", "full_name", "email", "row_data", "data_snapshot"}


@pytest.fixture
def client():
    return APIClient()


def test_verify_by_dni_returns_list(client):
    person = make_person(dni="12345678")
    add_certificate(person, name="Curso Python", token="tok-a")
    add_certificate(person, name="Curso Java", token="tok-b")

    response = client.get(VERIFY_DNI_URL, {"dni": "12345678"})

    assert response.status_code == 200
    certificates = response.json()["certificates"]
    assert len(certificates) == 2
    assert {item["certificate_type_name"] for item in certificates} == {
        "Curso Python",
        "Curso Java",
    }
    assert {item["status"] for item in certificates} == {"issued"}
    assert {item["token"] for item in certificates} == {"tok-a", "tok-b"}


def test_verify_by_dni_returns_certificate_code(client):
    person = make_person(dni="12345678")
    add_certificate(person, name="Curso Python", token="tok-a")

    certificates = client.get(VERIFY_DNI_URL, {"dni": "12345678"}).json()["certificates"]

    assert certificates[0]["certificate_code"] == "CERT-tok-a"


def test_verify_by_dni_returns_empty_if_unknown(client):
    response = client.get(VERIFY_DNI_URL, {"dni": "00000000"})
    assert response.status_code == 200
    assert response.json() == {"certificates": []}


def test_verify_by_dni_uniform_response(client):
    make_person(dni="11111111")  # exists, no certificates
    empty = client.get(VERIFY_DNI_URL, {"dni": "11111111"})
    unknown = client.get(VERIFY_DNI_URL, {"dni": "22222222"})

    assert empty.status_code == unknown.status_code == 200
    assert empty.json() == unknown.json() == {"certificates": []}


def test_verify_by_dni_does_not_leak_pii(client):
    person = make_person(dni="12345678", full_name="Juan Pérez")
    add_certificate(person, token="tok-a")

    payload = client.get(VERIFY_DNI_URL, {"dni": "12345678"}).json()
    assert FORBIDDEN_FIELDS.isdisjoint(payload["certificates"][0])
    assert "12345678" not in str(payload)
    assert "Juan Pérez" not in str(payload)


def test_verify_by_dni_with_revoked_certificate(client):
    person = make_person(dni="12345678")
    add_certificate(person, token="tok-a", revoked=True)

    certificates = client.get(VERIFY_DNI_URL, {"dni": "12345678"}).json()["certificates"]
    assert certificates[0]["status"] == "revoked"


def test_verify_by_dni_audit_logged(client):
    make_person(dni="12345678")
    client.get(VERIFY_DNI_URL, {"dni": "12345678"})
    assert AuditLog.objects.filter(action="verify_by_dni").exists()


def test_verify_by_dni_invalid_format_returns_400(client):
    response = client.get(VERIFY_DNI_URL, {"dni": "abc"})
    assert response.status_code == 400
    assert response.json()["code"] == "validation_error"


def test_verify_by_token_returns_certificate(client):
    _certificate, token = make_certificate(name="Curso Python", token="tok-a")

    response = client.get(VERIFY_TOKEN_URL.format(token=token.token))

    assert response.status_code == 200
    body = response.json()
    assert body["certificate_type_name"] == "Curso Python"
    assert body["status"] == "issued"
    assert body["revoked_at"] is None
    assert body["revocation_reason"] is None


def test_verify_by_token_invalid_returns_404(client):
    response = client.get(VERIFY_TOKEN_URL.format(token="does-not-exist"))
    assert response.status_code == 404
    assert response.json()["code"] == "token_not_found"


def test_verify_by_token_expired_returns_410(client):
    _certificate, token = make_certificate(
        token="tok-expired",
        expires_at=datetime.now(UTC) - timedelta(hours=1),
    )
    response = client.get(VERIFY_TOKEN_URL.format(token=token.token))
    assert response.status_code == 410
    assert response.json()["code"] == "token_expired"


def test_verify_by_token_increments_scan_count(client):
    _certificate, token = make_certificate(token="tok-a")

    client.get(VERIFY_TOKEN_URL.format(token=token.token))

    token.refresh_from_db()
    assert token.scan_count == 1


def test_verify_by_token_returns_revoked_status(client):
    _certificate, token = make_certificate(token="tok-a", revoked=True)

    body = client.get(VERIFY_TOKEN_URL.format(token=token.token)).json()

    assert body["status"] == "revoked"
    assert body["revocation_reason"] == "Error en los datos"
    assert body["revoked_at"] is not None


def test_verify_by_token_does_not_leak_pii(client):
    _certificate, token = make_certificate(token="tok-a", revoked=True)

    body = client.get(VERIFY_TOKEN_URL.format(token=token.token)).json()

    assert FORBIDDEN_FIELDS.isdisjoint(body)
    assert "Juan Pérez" not in str(body)


def test_verify_public_no_auth_required(client):
    _certificate, token = make_certificate(dni="12345678", token="tok-a")

    by_dni = client.get(VERIFY_DNI_URL, {"dni": "12345678"})
    by_token = client.get(VERIFY_TOKEN_URL.format(token=token.token))

    assert by_dni.status_code == 200
    assert by_token.status_code == 200


def _mean(samples: list[float]) -> float:
    return sum(samples) / len(samples)


@pytest.mark.slow
@pytest.mark.rnf("RNF-24")
def test_verify_by_dni_response_time_is_uniform(client):
    """Best-effort anti-enumeration timing guard (RN-11.5, RNF-24).

    RNF-24 targets a deviation below 50 ms, but CI runs on shared,
    noisy containers, so this regression guard uses a generous 150 ms
    threshold instead of a precise benchmark. Real measurements live
    out of band (see docs/spec/04-performance.md).
    """
    person = make_person(dni="12345678")
    add_certificate(person, token="tok-a")
    known, unknown = "12345678", "00000000"

    def timed(dni: str) -> float:
        cache.clear()  # reset throttling so a 429 never skews a sample
        start = time.perf_counter()
        response = client.get(VERIFY_DNI_URL, {"dni": dni})
        elapsed = time.perf_counter() - start
        assert response.status_code == 200
        return elapsed

    cache.clear()
    client.get(VERIFY_DNI_URL, {"dni": unknown})  # warm up connections

    known_samples = [timed(known) for _ in range(3)]
    unknown_samples = [timed(unknown) for _ in range(3)]

    assert abs(_mean(known_samples) - _mean(unknown_samples)) < 0.150
