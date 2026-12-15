"""RNF-47: las restricciones de formato valen igual en PostgreSQL y en SQLite/D1."""
import uuid
from datetime import date

import pytest
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from apps.persistence import models as m
from apps.persistence.models.issuance_order import IssuanceOrder, OrderLeaf

pytestmark = [pytest.mark.django_db, pytest.mark.rnf("RNF-47")]

HASH = "0123456789abcdef" * 4


@pytest.fixture
def participant():
    ctype = m.CertificateType.objects.create(code="PY", name="PY")
    template = m.Template.objects.create(certificate_type=ctype, name="T")
    m.TemplateVersion.objects.create(
        template=template, version=1, pdf_uri="s3://x.pdf", pdf_sha256=HASH,
        page_count=1, width_pt=595, height_pt=842,
    )
    person = m.Person.objects.create(dni="12345678", full_name="Persona")
    enrollment = m.Enrollment.objects.create(
        certificate_type=ctype, name="Promoción", issue_date=date(2026, 12, 14)
    )
    return m.PersonEnrollment.objects.create(enrollment=enrollment, person=person, source_row=1)


def _order(participant, **values):
    data = {
        "enrollment": participant.enrollment,
        "template_version": m.TemplateVersion.objects.get(),
        "template_version_sha256": HASH,
        "code": uuid.uuid4().hex[:12],
        "participants_count": 1,
        "data_root": HASH,
        "order_salt": HASH[:32],
        "required_signatures": 1,
        "pdf_uri": "s3://o.pdf",
        "pdf_sha256": HASH,
        "voided_at": timezone.now(),
    }
    return IssuanceOrder.objects.create(**{**data, **values})


def _rejects(constraint, write):
    with pytest.raises(IntegrityError, match=constraint), transaction.atomic():
        write()


@pytest.mark.parametrize("dni", ["1234567", "1234567X", " 1234567", ""])
def test_signer_dni_with_wrong_format_is_rejected(dni):
    _rejects("ck_signer_dni_format", lambda: m.Signer.objects.create(dni=dni, full_name="F"))


@pytest.mark.parametrize("fingerprint", ["a" * 63, "A" * 64, "g" * 64])
def test_signer_fingerprint_with_wrong_format_is_rejected(fingerprint):
    _rejects(
        "ck_signer_fingerprint_format",
        lambda: m.Signer.objects.create(
            dni="87654321", full_name="F", certificate_fingerprint=fingerprint
        ),
    )


@pytest.mark.parametrize("fingerprint", ["", HASH])
def test_signer_with_valid_format_is_accepted(fingerprint):
    signer = m.Signer.objects.create(
        dni="00000001", full_name="F", certificate_fingerprint=fingerprint
    )

    assert m.Signer.objects.filter(pk=signer.pk).exists()


@pytest.mark.parametrize("root", [HASH[:-1], HASH.upper(), "z" * 64])
def test_order_data_root_with_wrong_format_is_rejected(participant, root):
    _rejects("ck_issuance_order_data_root", lambda: _order(participant, data_root=root))


@pytest.mark.parametrize("salt", ["a" * 31, "A" * 32, "g" * 32])
def test_order_salt_with_wrong_format_is_rejected(participant, salt):
    _rejects("ck_issuance_order_salt", lambda: _order(participant, order_salt=salt))


def test_order_salt_longer_than_64_is_rejected_by_the_database(participant):
    # PostgreSQL corta antes por el largo de la columna; SQLite, por el CHECK.
    if connection.vendor != "sqlite":
        pytest.skip("en PostgreSQL lo rechaza varchar(64)")
    _rejects("ck_issuance_order_salt", lambda: _order(participant, order_salt="a" * 65))


@pytest.mark.parametrize("salt", ["a" * 32, "a" * 64])
def test_order_salt_at_the_limits_is_accepted(participant, salt):
    assert _order(participant, order_salt=salt).pk


@pytest.mark.parametrize("leaf_hash", [HASH[:-1], HASH.upper(), "z" * 64])
def test_leaf_hash_with_wrong_format_is_rejected(participant, leaf_hash):
    order = _order(participant)

    _rejects(
        "ck_order_leaf_hash",
        lambda: OrderLeaf.objects.create(
            order=order, person_enrollment=participant, leaf_index=0, leaf_hash=leaf_hash
        ),
    )


@pytest.mark.skipif(connection.vendor != "sqlite", reason="solo SQLite/D1")
def test_sqlite_schema_does_not_use_regexp():
    with connection.cursor() as cursor:
        cursor.execute("SELECT name FROM sqlite_master WHERE sql LIKE '%REGEXP%'")
        tables = [row[0] for row in cursor.fetchall()]

    assert tables == []
