"""Servicio de la orden de emisión firmada (RF-26, INV-15, INV-16, RN-26.3, RN-26.9..RN-26.13, RN-26.18..RN-26.20).

Base de datos real, verificador PAdES real y firmas sintéticas (`_signing_fixtures`).
"""
import hashlib

import pytest

from apps.application.signing.service import IssuanceOrderService
from apps.domain.exceptions import DomainError
from apps.domain.signing.merkle import merkle_root
from apps.domain.signing.participants import order_leaves, stable_participant_data
from apps.infrastructure.signing.certificate_trust import PyHankoCertificateTrust
from apps.infrastructure.signing.pades_verifier import PadesOrderSignatureVerifier
from apps.persistence.models import AuditLog, OrderSignature, Signer
from tests.integration._order_factories import make_ready_enrollment
from tests.unit._signing_fixtures import (
    NOW,
    certificate_der,
    make_ca,
    make_crl,
    make_identity,
    sign_pdf,
)

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-26")]

SLOTS_TWO = [{"role": "Director", "designated_dni": None}, {"role": "Decano", "designated_dni": None}]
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


@pytest.fixture(scope="module")
def luis(ca):
    return make_identity("87654321", given_name="Luis", surname="SOTO DEMO", ca=ca)


def _service(ca, *, with_crl=True, **kwargs) -> IssuanceOrderService:
    trust = PyHankoCertificateTrust(
        trust_roots_der=[certificate_der(ca[0])], crls_der=[make_crl(ca)] if with_crl else []
    )
    return IssuanceOrderService(
        verifier=PadesOrderSignatureVerifier(), trust_checker=trust, clock=lambda: NOW, **kwargs
    )


def _register(*identities):
    for identity in identities:
        subject = identity.certificate.subject.rfc4514_string()
        dni = subject.split("PNOPE-")[1][:8]
        Signer.objects.create(dni=dni, full_name=f"Firmante {dni}")


def _stored_pdf(service, order) -> bytes:
    from apps.application.registry import get_repository

    uri, _ = get_repository("issuance_order").latest_pdf(order.id)
    return get_repository("storage").get(uri)


def _actions(entity_id=None):
    qs = AuditLog.objects.all()
    return sorted(qs.values_list("action", flat=True))


# --- Crear la orden (RN-26.3, RN-26.4) ---------------------------------------------------


@pytest.mark.inv("INV-15")
def test_create_order_covers_the_pending_participants_and_stores_the_pdf(ca):
    enrollment = make_ready_enrollment(3)
    order = _service(ca).create_order(enrollment.id, SLOTS_TWO, actor="admin")

    assert order.code.startswith("OE-2026-")
    assert (order.participants_count, order.required_signatures) == (3, 2)
    assert len(order.data_root) == 64 and len(order.order_salt) >= 32
    pdf = _stored_pdf(None, order)
    assert hashlib.sha256(pdf).hexdigest() == order.pdf_sha256
    from io import BytesIO

    from pypdf import PdfReader

    text = "".join(PdfReader(BytesIO(pdf)).pages[0].extract_text().split())
    assert order.code in text and order.data_root in text and "2firmas" in text


@pytest.mark.inv("INV-15")
def test_create_order_data_root_matches_the_participants_in_id_order(ca):
    from apps.persistence.models import PersonEnrollment

    enrollment = make_ready_enrollment(4)
    order = _service(ca).create_order(enrollment.id, SLOTS_ONE)

    people = sorted(PersonEnrollment.objects.filter(enrollment=enrollment), key=lambda p: str(p.id))
    data = [
        stable_participant_data(
            person_enrollment_id=p.id,
            dni=p.person.dni,
            full_name=p.person.full_name,
            email=p.person.email,
            row_data=p.row_data,
        )
        for p in people
    ]
    expected = merkle_root(order_leaves(bytes.fromhex(order.order_salt), data)).hex()
    assert order.data_root == expected


@pytest.mark.inv("INV-15")
def test_create_order_only_covers_pending_participants(ca):
    from apps.persistence.models import PersonEnrollment

    enrollment = make_ready_enrollment(3)
    first = PersonEnrollment.objects.filter(enrollment=enrollment).order_by("source_row").first()
    PersonEnrollment.objects.filter(pk=first.pk).update(status="issued")

    assert _service(ca).create_order(enrollment.id, SLOTS_ONE).participants_count == 2


def test_create_order_audits_it(ca):
    enrollment = make_ready_enrollment(2)
    order = _service(ca).create_order(enrollment.id, SLOTS_ONE, actor="admin")
    entry = AuditLog.objects.get(action="issuance_order_created")
    assert str(entry.entity_id) == str(order.id)
    assert entry.metadata["participants_count"] == 2


@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        ({"ready": False}, "enrollment_not_ready"),
        ({"published": False}, "enrollment_has_no_published_template"),
        ({"participants": 0}, "no_pending_participants"),
    ],
)
def test_create_order_rejects_an_enrollment_that_cannot_be_ordered(ca, kwargs, code):
    enrollment = make_ready_enrollment(**{"participants": 2, **kwargs})
    with pytest.raises(DomainError) as exc:
        _service(ca).create_order(enrollment.id, SLOTS_ONE)
    assert exc.value.code == code
    assert not AuditLog.objects.filter(action="issuance_order_created").exists()


def test_create_order_rejects_an_unknown_enrollment(ca):
    with pytest.raises(DomainError) as exc:
        _service(ca).create_order("00000000-0000-0000-0000-000000000000", SLOTS_ONE)
    assert exc.value.code == "not_found"


@pytest.mark.inv("INV-15")
def test_create_order_allows_only_one_pending_order_per_enrollment(ca):
    enrollment = make_ready_enrollment(2)
    service = _service(ca)
    service.create_order(enrollment.id, SLOTS_ONE)
    with pytest.raises(DomainError) as exc:
        service.create_order(enrollment.id, SLOTS_ONE)
    assert exc.value.code == "order_already_pending"


@pytest.mark.parametrize("count", [0, 5])
def test_create_order_requires_one_to_four_slots(ca, count):
    enrollment = make_ready_enrollment(2)
    slots = [{"role": f"R{i}", "designated_dni": None} for i in range(count)]
    with pytest.raises(DomainError) as exc:
        _service(ca).create_order(enrollment.id, slots)
    assert exc.value.code == "invalid_required_signatures"


@pytest.mark.inv("INV-16")
def test_create_order_only_designates_registered_active_signers(ca, ana):
    enrollment = make_ready_enrollment(2)
    slots = [{"role": "Director", "designated_dni": "12345678"}]
    with pytest.raises(DomainError) as exc:
        _service(ca).create_order(enrollment.id, slots)
    assert exc.value.code == "signer_not_authorized"
    _register(ana)
    assert _service(ca).create_order(enrollment.id, slots).required_signatures == 1


def test_create_order_validates_the_designated_dni_format(ca):
    enrollment = make_ready_enrollment(2)
    with pytest.raises(DomainError) as exc:
        _service(ca).create_order(enrollment.id, [{"role": "x", "designated_dni": "123"}])
    assert exc.value.code == "invalid_dni"


# --- Importar firmas (RN-26.5..RN-26.13, RN-26.18..RN-26.20) ------------------------------


@pytest.mark.inv("INV-15")
def test_one_signature_authorizes_a_single_signature_order(ca, ana):
    _register(ana)
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_ONE)

    status = service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), ana), actor="admin")

    assert (status.state, status.signed, status.required) == ("authorized", 1, 1)
    row = OrderSignature.objects.get(order_id=order.id)
    assert row.signer.dni == "12345678" and row.revocation_method == "crl"
    assert row.signed_at == NOW and row.signed_at_source == "system"
    assert {"issuance_order_signed", "issuance_order_authorized"} <= set(_actions())


@pytest.mark.inv("INV-15")
def test_two_signatures_are_sequential_and_authorize_at_the_end(ca, ana, luis):
    _register(ana, luis)
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_TWO)

    first = service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), ana, field_name="Firma1"))
    assert (first.state, first.signed, first.missing_slots) == ("awaiting_signatures", 1, [2])
    assert "issuance_order_authorized" not in _actions()

    second = service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), luis, field_name="Firma2"))
    assert (second.state, second.signed) == ("authorized", 2)
    assert "issuance_order_authorized" in _actions()


@pytest.mark.inv("INV-15")
def test_importing_the_same_signed_pdf_twice_changes_nothing(ca, ana):
    _register(ana)
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_ONE)
    signed = sign_pdf(_stored_pdf(service, order), ana)

    service.import_signature(order.id, signed)
    again = service.import_signature(order.id, signed)

    assert (again.state, again.signed) == ("authorized", 1)
    assert OrderSignature.objects.filter(order_id=order.id).count() == 1
    assert AuditLog.objects.filter(action="issuance_order_signed").count() == 1


@pytest.mark.inv("INV-16")
def test_a_signer_who_is_not_registered_is_rejected_and_audited(ca, ana):
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_ONE)

    with pytest.raises(DomainError) as exc:
        service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), ana))

    assert exc.value.code == "signer_not_authorized"
    assert not OrderSignature.objects.exists()
    failed = AuditLog.objects.get(action="issuance_order_sign_failed")
    assert failed.metadata["code"] == "signer_not_authorized"


@pytest.mark.inv("INV-16")
def test_a_slot_reserved_for_another_signer_rejects_the_signature(ca, ana, luis):
    _register(ana, luis)
    service = _service(ca)
    order = service.create_order(
        make_ready_enrollment(2).id, [{"role": "Director", "designated_dni": "87654321"}]
    )
    with pytest.raises(DomainError) as exc:
        service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), ana))
    assert exc.value.code == "signer_not_designated"


@pytest.mark.inv("INV-15")
def test_the_same_signer_cannot_sign_two_slots_and_the_first_signature_survives(ca, ana):
    _register(ana)
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_TWO)
    service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), ana, field_name="Firma1"))

    with pytest.raises(DomainError) as exc:
        service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), ana, field_name="Firma2"))

    assert exc.value.code == "signer_already_signed"
    assert OrderSignature.objects.filter(order_id=order.id).count() == 1
    assert service.status(order.id).state == "awaiting_signatures"


@pytest.mark.inv("INV-16")
def test_a_certificate_from_an_untrusted_authority_is_rejected(ca, ana):
    stranger = make_identity("12345678", ca=make_ca())
    _register(ana)
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_ONE)
    with pytest.raises(DomainError) as exc:
        service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), stranger))
    assert exc.value.code == "signer_certificate_invalid"


@pytest.mark.inv("INV-16")
def test_unknown_revocation_is_rejected_unless_explicitly_tolerated(ca, ana):
    _register(ana)
    strict = _service(ca, with_crl=False)
    order = strict.create_order(make_ready_enrollment(2).id, SLOTS_ONE)
    signed = sign_pdf(_stored_pdf(strict, order), ana)
    with pytest.raises(DomainError) as exc:
        strict.import_signature(order.id, signed)
    assert exc.value.code == "signer_revocation_unknown"

    tolerant = _service(ca, with_crl=False, tolerate_unknown_revocation=True)
    assert tolerant.import_signature(order.id, signed).state == "authorized"
    assert OrderSignature.objects.get(order_id=order.id).revocation_method == "none"


@pytest.mark.inv("INV-15")
def test_a_signed_pdf_from_another_order_is_rejected(ca, ana):
    _register(ana)
    service = _service(ca)
    first = service.create_order(make_ready_enrollment(2, code="A", dni_base=70000000).id, SLOTS_ONE)
    second = service.create_order(make_ready_enrollment(2, code="B", dni_base=71000000).id, SLOTS_ONE)
    with pytest.raises(DomainError) as exc:
        service.import_signature(first.id, sign_pdf(_stored_pdf(service, second), ana))
    assert exc.value.code == "signed_pdf_not_derived_from_order"


@pytest.mark.parametrize(
    ("payload", "code"),
    [
        (b"no es un pdf", "invalid_pdf"),
        (b"%PDF-1.7\n" + b"x" * (6 * 1024 * 1024), "signed_pdf_too_large"),
        (b"%PDF-1.7\n1 0 obj << /JavaScript (app.alert(1)) >> endobj\n%%EOF\n", "pdf_has_javascript"),
    ],
)
def test_imported_files_must_be_small_real_pdfs_without_scripts(ca, payload, code):
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_ONE)
    with pytest.raises(DomainError) as exc:
        service.import_signature(order.id, payload)
    assert exc.value.code == code


@pytest.mark.inv("INV-15")
def test_a_voided_order_accepts_no_signatures(ca, ana):
    _register(ana)
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_ONE)
    signed = sign_pdf(_stored_pdf(service, order), ana)
    service.void(order.id, "Cambió la lista", actor="admin")
    with pytest.raises(DomainError) as exc:
        service.import_signature(order.id, signed)
    assert exc.value.code == "order_voided"


@pytest.mark.inv("INV-15")
def test_an_authorized_order_accepts_no_more_signatures(ca, ana, luis):
    _register(ana, luis)
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_ONE)
    service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), ana))
    with pytest.raises(DomainError) as exc:
        service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), luis, field_name="Firma2"))
    assert exc.value.code == "order_already_authorized"


def test_importing_into_an_unknown_order_fails_with_not_found(ca, ana):
    with pytest.raises(DomainError) as exc:
        _service(ca).import_signature("00000000-0000-0000-0000-000000000000", b"%PDF-1.7\n%%EOF")
    assert exc.value.code == "not_found"


# --- Anular y consultar (RN-26.13, RN-26.19) -----------------------------------------------


@pytest.mark.inv("INV-15")
def test_void_marks_the_order_audits_it_and_is_idempotent(ca):
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_ONE)

    service.void(order.id, "Cambió la lista", actor="admin")
    service.void(order.id, "otro motivo", actor="admin")

    assert service.status(order.id).state == "void"
    entries = AuditLog.objects.filter(action="issuance_order_voided")
    assert entries.count() == 1 and entries.first().metadata["reason"] == "Cambió la lista"


def test_void_requires_a_reason(ca):
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_ONE)
    with pytest.raises(DomainError) as exc:
        service.void(order.id, "   ")
    assert exc.value.code == "void_reason_required"
    assert service.status(order.id).state == "awaiting_signatures"


def test_a_voided_order_no_longer_blocks_a_new_one_for_the_enrollment(ca):
    enrollment = make_ready_enrollment(2)
    service = _service(ca)
    first = service.create_order(enrollment.id, SLOTS_ONE)
    service.void(first.id, "Corrección")
    assert service.create_order(enrollment.id, SLOTS_ONE).id != first.id


@pytest.mark.inv("INV-15")
def test_is_authorized_is_true_only_with_all_signatures_and_not_void(ca, ana):
    _register(ana)
    service = _service(ca)
    order = service.create_order(make_ready_enrollment(2).id, SLOTS_ONE)
    assert service.is_authorized(order.id) is False
    service.import_signature(order.id, sign_pdf(_stored_pdf(service, order), ana))
    assert service.is_authorized(order.id) is True
    service.void(order.id, "Corrección")
    assert service.is_authorized(order.id) is False


# --- Firmantes (RN-26.13) ------------------------------------------------------------------


@pytest.mark.inv("INV-16")
def test_register_and_remove_signer_are_audited_without_secrets(ca):
    service = _service(ca)
    service.register_signer("12345678", "Ana Pérez", actor="admin")
    assert Signer.objects.get(dni="12345678").active is True
    service.remove_signer("12345678", actor="admin")
    assert Signer.objects.get(dni="12345678").active is False
    assert {"signer_registered", "signer_removed"} <= set(_actions())
    assert AuditLog.objects.get(action="signer_registered").metadata["dni"] == "12345678"


def test_file_check_does_not_reject_a_pdf_that_merely_contains_marker_bytes():
    """Regresión: `/AA` o `/JS` aparecían por azar en flujos comprimidos y rechazaban PDFs válidos."""
    import io

    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pageCompression=0)
    pdf.drawString(72, 700, "/AA /JS /Launch /OpenAction")
    pdf.save()
    IssuanceOrderService._check_file(buffer.getvalue())  # no debe lanzar
