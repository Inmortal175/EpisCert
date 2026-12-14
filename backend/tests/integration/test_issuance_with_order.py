"""Emisión condicionada a la orden firmada (RF-26, RN-26.10, INV-15).

Base real, render real y firmas sintéticas. Con `signed_order_required` la emisión exige una
orden autorizada; cada certificado guarda su hoja y su prueba de Merkle, y una fila cuyos
datos ya no coinciden con lo firmado falla sin afectar a las demás (RN-09.2).
"""
import pytest

from apps.application.issuance import IssuanceService
from apps.application.registry import get_repository
from apps.application.signing.service import IssuanceOrderService
from apps.domain.exceptions import DomainError
from apps.domain.signing.merkle import verify_inclusion
from apps.infrastructure.signing.certificate_trust import PyHankoCertificateTrust
from apps.infrastructure.signing.pades_verifier import PadesOrderSignatureVerifier
from apps.persistence.models import Certificate, Enrollment, PersonEnrollment, Signer
from tests.integration._order_factories import make_issuable_enrollment
from tests.unit._signing_fixtures import (
    NOW,
    certificate_der,
    make_ca,
    make_crl,
    make_identity,
    sign_pdf,
)

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-26")]

SLOTS_ONE = [{"role": "Director", "designated_dni": None}]


@pytest.fixture(autouse=True)
def _isolated_storage(storage_tmp):
    return storage_tmp


@pytest.fixture(scope="module")
def ca():
    return make_ca()


@pytest.fixture(scope="module")
def ana(ca):
    return make_identity("12345678", given_name="Ana", surname="PRUEBA LOPEZ", ca=ca)


def _order_service(ca) -> IssuanceOrderService:
    trust = PyHankoCertificateTrust(
        trust_roots_der=[certificate_der(ca[0])], crls_der=[make_crl(ca)]
    )
    return IssuanceOrderService(
        verifier=PadesOrderSignatureVerifier(), trust_checker=trust, clock=lambda: NOW
    )


def _stored_pdf(order) -> bytes:
    uri, _ = get_repository("issuance_order").latest_pdf(order.id)
    return get_repository("storage").get(uri)


def _authorized_order(ca, ana, enrollment):
    Signer.objects.get_or_create(dni="12345678", defaults={"full_name": "Ana Prueba"})
    service = _order_service(ca)
    order = service.create_order(enrollment.id, SLOTS_ONE, actor="admin")
    service.import_signature(order.id, sign_pdf(_stored_pdf(order), ana))
    return service, order


def _require_order(value: bool = True) -> None:
    get_repository("institution_settings").set_signed_order_required(value)


def _issue(enrollment) -> object:
    return IssuanceService().issue_batch(enrollment.id)


def _status(enrollment) -> str:
    return Enrollment.objects.get(pk=enrollment.pk).status


def test_without_the_requirement_certificates_carry_no_order():
    enrollment = make_issuable_enrollment(2)
    result = _issue(enrollment)
    assert result.issued == 2
    assert Certificate.objects.filter(order__isnull=False).count() == 0


@pytest.mark.inv("INV-15")
def test_with_the_requirement_and_no_order_the_batch_is_rejected_untouched():
    _require_order()
    enrollment = make_issuable_enrollment(2)
    with pytest.raises(DomainError) as exc:
        _issue(enrollment)
    assert exc.value.code == "signed_order_required"
    assert _status(enrollment) == "ready"
    assert Certificate.objects.count() == 0


@pytest.mark.inv("INV-15")
def test_an_order_still_awaiting_signatures_does_not_authorize_issuing(ca):
    _require_order()
    enrollment = make_issuable_enrollment(2)
    _order_service(ca).create_order(enrollment.id, SLOTS_ONE)
    with pytest.raises(DomainError) as exc:
        _issue(enrollment)
    assert exc.value.code == "signed_order_required"


@pytest.mark.inv("INV-15")
def test_a_voided_order_does_not_authorize_issuing(ca, ana):
    _require_order()
    enrollment = make_issuable_enrollment(2)
    service, order = _authorized_order(ca, ana, enrollment)
    service.void(order.id, "Cambió la lista")
    with pytest.raises(DomainError) as exc:
        _issue(enrollment)
    assert exc.value.code == "signed_order_required"


@pytest.mark.inv("INV-15")
def test_an_authorized_order_lets_each_certificate_keep_its_leaf_and_proof(ca, ana):
    _require_order()
    enrollment = make_issuable_enrollment(3)
    _, order = _authorized_order(ca, ana, enrollment)

    result = _issue(enrollment)

    assert (result.issued, result.errors) == (3, 0)
    certificates = list(Certificate.objects.filter(order_id=order.id))
    assert len(certificates) == 3
    assert sorted(c.order_leaf_index for c in certificates) == [0, 1, 2]
    leaves = {
        row["person_enrollment_id"]: row
        for row in get_repository("issuance_order").leaves(order.id)
    }
    for certificate in certificates:
        stored = leaves[str(certificate.person_enrollment_id)]
        assert certificate.order_leaf_index == stored["index"]
        assert verify_inclusion(
            bytes.fromhex(stored["leaf"]),
            certificate.order_leaf_index,
            order.participants_count,
            [bytes.fromhex(h) for h in certificate.order_proof],
            bytes.fromhex(order.data_root),
        )


@pytest.mark.inv("INV-15")
def test_a_participant_whose_data_changed_fails_alone_with_order_data_mismatch(ca, ana):
    _require_order()
    enrollment = make_issuable_enrollment(3)
    _authorized_order(ca, ana, enrollment)
    victim = PersonEnrollment.objects.filter(enrollment=enrollment).order_by("source_row").first()
    PersonEnrollment.objects.filter(pk=victim.pk).update(row_data={"nota": "20 (alterada)"})

    result = _issue(enrollment)

    assert (result.issued, result.errors) == (2, 1)
    assert result.error_details[0]["error_code"] == "order_data_mismatch"
    assert result.error_details[0]["person_enrollment_id"] == str(victim.pk)
    assert not Certificate.objects.filter(person_enrollment=victim).exists()


@pytest.mark.inv("INV-15")
def test_a_participant_added_after_the_order_is_not_covered(ca, ana):
    from apps.persistence.models import Person

    _require_order()
    enrollment = make_issuable_enrollment(2)
    _authorized_order(ca, ana, enrollment)
    batch = PersonEnrollment.objects.filter(enrollment=enrollment).first().batch
    late = PersonEnrollment.objects.create(
        enrollment=enrollment,
        person=Person.objects.create(dni="79999999", full_name="Llegó Tarde"),
        batch=batch,
        source_row=99,
        status="pending",
        row_data={"nota": "11"},
    )

    result = _issue(enrollment)

    assert (result.issued, result.errors) == (2, 1)
    assert result.error_details[0]["person_enrollment_id"] == str(late.pk)
    assert result.error_details[0]["error_code"] == "order_data_mismatch"


@pytest.mark.inv("INV-15")
def test_the_requirement_is_checked_before_queuing_an_async_batch():
    _require_order()
    enrollment = make_issuable_enrollment(2)
    with pytest.raises(DomainError) as exc:
        IssuanceService(async_threshold=0).request_issue(enrollment.id)
    assert exc.value.code == "signed_order_required"
    assert _status(enrollment) == "ready"


@pytest.mark.inv("INV-15")
def test_the_async_worker_also_issues_under_the_authorized_order(ca, ana):
    _require_order()
    enrollment = make_issuable_enrollment(2)
    _, order = _authorized_order(ca, ana, enrollment)
    Enrollment.objects.filter(pk=enrollment.pk).update(status="issuing")

    result = IssuanceService().process_enrollment(enrollment.id)

    assert (result.issued, result.errors) == (2, 0)
    assert Certificate.objects.filter(order_id=order.id).count() == 2


@pytest.mark.inv("INV-15")
def test_stored_leaves_cannot_be_altered_or_deleted(ca, ana):
    from django.db import connection, transaction

    enrollment = make_issuable_enrollment(2)
    order = _order_service(ca).create_order(enrollment.id, SLOTS_ONE)
    for sql in ("UPDATE order_leaf SET leaf_hash = repeat('a', 64)", "DELETE FROM order_leaf"):
        with pytest.raises(Exception) as exc, transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(sql)
        assert "order_leaf_immutable" in str(exc.value)
    assert len(get_repository("issuance_order").leaves(order.id)) == 2


@pytest.mark.inv("INV-15")
def test_a_template_version_newer_than_the_signed_one_rejects_the_batch_untouched(ca, ana):
    """La orden fija la plantilla firmada (RN-26.9): otra versión vigente no se emite en silencio."""
    from apps.persistence.models import Template, TemplateVersion

    _require_order()
    enrollment = make_issuable_enrollment(2)
    _authorized_order(ca, ana, enrollment)
    template = Template.objects.get(certificate_type=enrollment.certificate_type)
    TemplateVersion.objects.create(
        template=template, version=2, pdf_uri="s3://x2.pdf", pdf_sha256="1" * 64, page_count=1,
        width_pt=595.0, height_pt=842.0, pdf_presigned=False, published_at=NOW,
    )

    with pytest.raises(DomainError) as exc:
        _issue(enrollment)

    assert exc.value.code == "order_template_mismatch"
    assert _status(enrollment) == "ready"
    assert Certificate.objects.count() == 0
