"""Verification cache in VerificationService (RF-11, RF-12, ADR-026).

RN-11.11: DNI results (also empty ones) are served from the cache.
RN-11.12: the cache is renewed only by admin changes (after commit).
RN-11.13: audit and scan_count stay per request.
RN-11.14: if the cache fails, PostgreSQL answers.
RN-12.7: token expiry is evaluated on every request.
"""
from datetime import UTC, datetime, timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from freezegun import freeze_time

from apps.application.registry import get_repository
from apps.application.revocation import RevocationService
from apps.application.verification import VerificationService
from apps.domain.exceptions import DomainError
from apps.persistence.models import AuditLog, CertificateType, Person, VerificationToken
from tests.integration._public_factories import add_certificate, make_certificate

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-11")]

READ_TABLES = (
    "person",
    "certificate",
    "verification_token",
    "certificate_type",
    "template",
)


def _selects(queries) -> list[str]:
    return [
        q["sql"]
        for q in queries
        if q["sql"].lstrip().upper().startswith("SELECT")
        and any(table in q["sql"] for table in READ_TABLES)
    ]


def _second_call_selects(call):
    call()
    with CaptureQueriesContext(connection) as ctx:
        result = call()
    return result, _selects(ctx.captured_queries)


# --- RN-11.11 / RN-11.13: hits, audit -------------------------------------


def test_by_dni_when_repeated_is_served_from_cache_without_selects():
    make_certificate(dni="11112222", token="tok-c1")
    service = VerificationService()

    result, selects = _second_call_selects(lambda: service.by_dni("11112222"))

    assert len(result) == 1
    assert selects == []


def test_by_dni_when_unknown_is_also_cached():
    service = VerificationService()

    result, selects = _second_call_selects(lambda: service.by_dni("99990000"))

    assert result == []
    assert selects == []


def test_by_dni_when_served_from_cache_still_audits_every_request():
    make_certificate(dni="11113333", token="tok-c2")
    service = VerificationService()
    before = AuditLog.objects.filter(action="verify_by_dni").count()

    service.by_dni("11113333", ip="10.0.0.1")
    service.by_dni("11113333", ip="10.0.0.1")

    rows = AuditLog.objects.filter(action="verify_by_dni").order_by("created_at")
    assert rows.count() == before + 2
    assert [row.metadata["result"] for row in rows][-2:] == ["ok", "ok"]


def test_by_token_when_repeated_is_served_from_cache_without_selects():
    make_certificate(token="tok-c3")
    service = VerificationService()

    view, selects = _second_call_selects(lambda: service.by_token("tok-c3"))

    assert view.status == "issued"
    assert selects == []


def test_by_token_when_served_from_cache_still_counts_scans_and_audits():
    _, token = make_certificate(token="tok-c4")
    service = VerificationService()
    before = AuditLog.objects.filter(action="verify_by_qr").count()

    service.by_token("tok-c4")
    service.by_token("tok-c4")

    assert VerificationToken.objects.get(pk=token.pk).scan_count == 2
    assert AuditLog.objects.filter(action="verify_by_qr").count() == before + 2


def test_by_token_when_unknown_is_cached_and_still_audited():
    service = VerificationService()
    before = AuditLog.objects.filter(action="verify_by_qr").count()

    for _ in range(2):
        with pytest.raises(DomainError) as exc:
            service.by_token("no-such-token")
        assert exc.value.code == "token_not_found"

    assert AuditLog.objects.filter(action="verify_by_qr").count() == before + 2


def test_document_by_token_when_repeated_uses_cache():
    certificate, _ = make_certificate(token="tok-c5")
    service = VerificationService()

    document, selects = _second_call_selects(
        lambda: service.document_by_token("tok-c5")
    )

    assert document.pdf_sha256 == certificate.pdf_sha256
    assert selects == []


# --- RN-12.7: expiry evaluated per request --------------------------------


def test_by_token_when_cached_token_expires_returns_expired():
    expires_at = datetime(2026, 6, 1, tzinfo=UTC)
    make_certificate(token="tok-c6", expires_at=expires_at)
    service = VerificationService()

    with freeze_time(expires_at - timedelta(minutes=1)):
        assert service.by_token("tok-c6").status == "issued"

    with freeze_time(expires_at + timedelta(minutes=1)):
        with pytest.raises(DomainError) as exc:
            service.by_token("tok-c6")

    assert exc.value.code == "token_expired"


# --- RN-11.12: invalidation only by admin changes (after commit) -----------


def test_revocation_when_committed_is_visible_on_next_token_lookup(
    django_capture_on_commit_callbacks,
):
    certificate, _ = make_certificate(token="tok-c7")
    service = VerificationService()
    assert service.by_token("tok-c7").status == "issued"

    with django_capture_on_commit_callbacks(execute=True):
        RevocationService().revoke(certificate.id, "Datos incorrectos", actor="admin")

    view = service.by_token("tok-c7")
    assert view.status == "revoked"
    assert view.revocation_reason == "Datos incorrectos"


def test_revocation_when_committed_is_visible_on_next_dni_lookup(
    django_capture_on_commit_callbacks,
):
    certificate, _ = make_certificate(dni="11114444", token="tok-c8")
    service = VerificationService()
    assert service.by_dni("11114444")[0].status == "issued"

    with django_capture_on_commit_callbacks(execute=True):
        RevocationService().revoke(certificate.id, "Datos incorrectos", actor="admin")

    assert service.by_dni("11114444")[0].status == "revoked"


def test_new_certificate_when_committed_appears_in_dni_lookup(
    django_capture_on_commit_callbacks,
):
    make_certificate(dni="11115555", token="tok-c9")
    service = VerificationService()
    assert len(service.by_dni("11115555")) == 1

    with django_capture_on_commit_callbacks(execute=True):
        add_certificate(Person.objects.get(dni="11115555"), token="tok-c10")

    assert len(service.by_dni("11115555")) == 2


def test_certificate_type_rename_when_committed_is_visible(
    django_capture_on_commit_callbacks,
):
    certificate, _ = make_certificate(token="tok-c11", name="Curso Viejo")
    service = VerificationService()
    assert service.by_token("tok-c11").certificate_type_name == "Curso Viejo"

    certificate_type = CertificateType.objects.get(name="Curso Viejo")
    certificate_type.name = "Curso Nuevo"
    with django_capture_on_commit_callbacks(execute=True):
        certificate_type.save()

    assert service.by_token("tok-c11").certificate_type_name == "Curso Nuevo"


def test_rerendered_pdf_when_committed_changes_cached_document_hash(
    django_capture_on_commit_callbacks,
):
    certificate, _ = make_certificate(token="tok-c12")
    service = VerificationService()
    assert service.document_by_token("tok-c12").pdf_sha256 == "1" * 64

    certificate.pdf_sha256 = "2" * 64
    with django_capture_on_commit_callbacks(execute=True):
        certificate.save(update_fields=["pdf_sha256"])

    assert service.document_by_token("tok-c12").pdf_sha256 == "2" * 64


def test_change_when_not_committed_does_not_invalidate(
    django_capture_on_commit_callbacks,
):
    certificate, _ = make_certificate(token="tok-c13")
    service = VerificationService()
    service.by_token("tok-c13")

    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        certificate.pdf_sha256 = "3" * 64
        certificate.save(update_fields=["pdf_sha256"])

    assert callbacks, "la invalidación debe diferirse hasta el commit"
    assert service.document_by_token("tok-c13").pdf_sha256 == "1" * 64


def test_scan_count_increment_does_not_invalidate_cache():
    make_certificate(token="tok-c14")
    service = VerificationService()
    service.by_token("tok-c14")

    _, selects = _second_call_selects(lambda: service.by_token("tok-c14"))

    assert selects == []


# --- RN-11.14: fail-open ---------------------------------------------------


def test_by_dni_when_cache_fails_answers_from_database(monkeypatch, caplog):
    make_certificate(dni="11116666", token="tok-c15")
    adapter = get_repository("verification_cache")

    def _boom(*args, **kwargs):
        raise ConnectionError("redis down")

    monkeypatch.setattr(adapter, "_backend", type("B", (), {
        "get": staticmethod(_boom),
        "set": staticmethod(_boom),
        "add": staticmethod(_boom),
        "incr": staticmethod(_boom),
    })())

    result = VerificationService().by_dni("11116666")

    assert len(result) == 1
    assert any(record.levelname == "WARNING" for record in caplog.records)
