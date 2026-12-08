"""Unit tests for VerificationService (pure, in-memory fakes).

RF-11 (verify by DNI) and RF-12 (verify by QR token). No database:
repositories are replaced by fakes so the application layer is tested in
isolation, and PII exposure can be asserted on the DTO contract.
"""
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from apps.application.verification import (
    CertificateSummary,
    CertificateView,
    VerificationService,
)
from apps.domain.cache import NullVerificationCache
from apps.domain.exceptions import DomainError

ISSUED_AT = datetime(2026, 1, 15, 10, 30, tzinfo=UTC)


class FakeAuditLogRepository:
    def __init__(self):
        self.entries = []

    def create(self, *, action, entity_type, entity_id=None, metadata=None, actor=""):
        entry = {
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "metadata": metadata or {},
            "actor": actor,
        }
        self.entries.append(entry)
        return entry


class FakePersonRepository:
    def __init__(self, person=None):
        self.person = person

    def find_by_dni(self, dni):
        if self.person is not None and self.person.dni == dni:
            return self.person
        return None


class FakeCertificateRepository:
    def __init__(self, certificates=None):
        self.certificates = list(certificates or [])

    def list_by_person_dni(self, dni):
        return list(self.certificates)


class FakeVerificationTokenRepository:
    def __init__(self, token=None):
        self.token = token
        self.incremented = []

    def find_by_token(self, token):
        if self.token is not None and self.token.token == token:
            return self.token
        return None

    def increment_scan_count(self, token_id):
        self.incremented.append(token_id)


def make_person(dni="12345678", person_id="person-1"):
    return SimpleNamespace(id=person_id, dni=dni, full_name="Juan Pérez")


def make_certificate(
    name="Curso Python",
    token="opaque-token",
    revoked=False,
    issued_at=ISSUED_AT,
):
    revocation = None
    if revoked:
        revocation = SimpleNamespace(
            revoked_at=ISSUED_AT + timedelta(days=1),
            reason="Error en los datos",
        )
    certificate_type = SimpleNamespace(name=name)
    template = SimpleNamespace(certificate_type=certificate_type)
    template_version = SimpleNamespace(template=template)
    return SimpleNamespace(
        id="certificate-1",
        pdf_uri="file:///certificates/certificate-1.pdf",
        pdf_sha256="1" * 64,
        template_version=template_version,
        verification_token=SimpleNamespace(token=token),
        revocation=revocation,
        is_revoked=revoked,
        issued_at=issued_at,
    )


def make_token(certificate, token="opaque-token", expires_at=None, token_id="token-1"):
    return SimpleNamespace(
        id=token_id,
        token=token,
        certificate=certificate,
        expires_at=expires_at,
    )


def build_service(
    person=None, certificates=None, token=None, audit=None
):
    return VerificationService(
        person_repository=FakePersonRepository(person),
        certificate_repository=FakeCertificateRepository(certificates),
        verification_token_repository=FakeVerificationTokenRepository(token),
        audit_log_repository=audit or FakeAuditLogRepository(),
        verification_cache=NullVerificationCache(),
    )


@pytest.mark.rf("RF-11")
def test_verification_by_dni_returns_empty_if_no_person():
    service = build_service(person=None, certificates=[make_certificate()])
    assert service.by_dni("00000000", ip="10.0.0.1") == []


@pytest.mark.rf("RF-11")
def test_verification_by_dni_returns_empty_if_no_certificates():
    service = build_service(person=make_person(), certificates=[])
    assert service.by_dni("12345678") == []


@pytest.mark.rf("RF-11")
def test_verification_by_dni_returns_certificates():
    certificates = [
        make_certificate(name="Curso Python", token="t1"),
        make_certificate(name="Curso Java", token="t2"),
    ]
    service = build_service(person=make_person(), certificates=certificates)

    result = service.by_dni("12345678")

    assert len(result) == 2
    assert all(isinstance(item, CertificateSummary) for item in result)
    assert result[0].certificate_type_name == "Curso Python"
    assert result[0].issued_at == ISSUED_AT
    assert result[0].status == "issued"
    assert result[0].token == "t1"


@pytest.mark.rf("RF-11")
def test_verification_by_dni_returns_revoked_certificate_with_status():
    service = build_service(
        person=make_person(), certificates=[make_certificate(revoked=True)]
    )
    result = service.by_dni("12345678")
    assert result[0].status == "revoked"


@pytest.mark.rf("RF-11")
@pytest.mark.rnf("RNF-06")
def test_verification_by_dni_does_not_expose_pii():
    service = build_service(person=make_person(), certificates=[make_certificate()])
    result = service.by_dni("12345678")

    forbidden = {"dni", "full_name", "email", "row_data", "data_snapshot"}
    exposed = set(CertificateSummary.__dataclass_fields__)
    assert exposed.isdisjoint(forbidden)
    assert not any(hasattr(result[0], field) for field in forbidden)


@pytest.mark.rf("RF-11")
def test_verification_by_dni_records_audit_log():
    audit = FakeAuditLogRepository()
    service = build_service(
        person=make_person(), certificates=[make_certificate()], audit=audit
    )
    service.by_dni("12345678", ip="10.0.0.1")

    entry = audit.entries[-1]
    assert entry["action"] == "verify_by_dni"
    assert entry["metadata"] == {"ip": "10.0.0.1", "result": "ok", "count": 1}


@pytest.mark.rf("RF-11")
def test_verification_by_dni_uniform_response_unknown_vs_empty():
    unknown = build_service(person=None, certificates=[make_certificate()])
    empty = build_service(person=make_person(), certificates=[])

    assert unknown.by_dni("00000000") == empty.by_dni("12345678") == []


@pytest.mark.rf("RF-12")
def test_verification_by_token_not_found_raises():
    service = build_service(token=None)
    with pytest.raises(DomainError, match="token_not_found"):
        service.by_token("missing-token")


@pytest.mark.rf("RF-12")
def test_verification_by_token_expired_raises():
    expired = make_token(
        make_certificate(), expires_at=datetime.now(UTC) - timedelta(minutes=1)
    )
    service = build_service(token=expired)
    with pytest.raises(DomainError, match="token_expired"):
        service.by_token("opaque-token")


@pytest.mark.rf("RF-12")
def test_verification_by_token_returns_certificate_view():
    valid = make_token(make_certificate(name="Curso Python"))
    service = build_service(token=valid)

    result = service.by_token("opaque-token")

    assert isinstance(result, CertificateView)
    assert result.certificate_type_name == "Curso Python"
    assert result.issued_at == ISSUED_AT
    assert result.status == "issued"
    assert result.revoked_at is None
    assert result.revocation_reason is None


@pytest.mark.rf("RF-12")
def test_verification_by_token_returns_revocation_details():
    revoked = make_certificate(revoked=True)
    service = build_service(token=make_token(revoked))

    result = service.by_token("opaque-token")

    assert result.status == "revoked"
    assert result.revoked_at == ISSUED_AT + timedelta(days=1)
    assert result.revocation_reason == "Error en los datos"


@pytest.mark.rf("RF-12")
def test_verification_by_token_increments_scan_count():
    valid = make_token(make_certificate(), token_id="token-42")
    tokens = FakeVerificationTokenRepository(valid)
    service = VerificationService(
        person_repository=FakePersonRepository(),
        certificate_repository=FakeCertificateRepository(),
        verification_token_repository=tokens,
        audit_log_repository=FakeAuditLogRepository(),
    )

    service.by_token("opaque-token")

    assert tokens.incremented == ["token-42"]


@pytest.mark.rf("RF-12")
def test_verification_by_token_does_not_expose_pii():
    service = build_service(token=make_token(make_certificate(name="Curso Python")))
    result = service.by_token("opaque-token")

    forbidden = {"dni", "full_name", "email", "row_data", "data_snapshot"}
    exposed = set(CertificateView.__dataclass_fields__)
    assert exposed.isdisjoint(forbidden)
    assert not any(hasattr(result, field) for field in forbidden)
