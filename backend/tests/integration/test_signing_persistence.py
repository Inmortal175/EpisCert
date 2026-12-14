"""Persistencia de la orden de emisión firmada (RF-26, INV-15, INV-16).

Las garantías reales viven en la base de datos (UNIQUE, CHECK y triggers); los repositorios
traducen sus violaciones a errores de dominio. Sin mocks de la base (AGENTS.md).
"""
from datetime import UTC, datetime

import pytest
from django.db import DatabaseError, IntegrityError, transaction

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError
from apps.persistence.models import (
    Certificate,
    InstitutionSettings,
    IssuanceOrder,
    OrderSignature,
    OrderSlot,
    Signer,
)
from tests.integration._public_factories import make_certificate

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-26")]

NOW = datetime(2026, 12, 13, 15, 0, tzinfo=UTC)
SALT_HEX = "ab" * 16
ROOT_HEX = "cd" * 32
FINGERPRINT = "ef" * 32


def _base():
    """Certificado ya emitido, del que se toman promoción y versión de plantilla."""
    certificate, _ = make_certificate()
    return certificate, certificate.person_enrollment.enrollment, certificate.template_version


def _order_kwargs(enrollment, version, **overrides):
    kwargs = {
        "enrollment": enrollment,
        "template_version": version,
        "template_version_sha256": version.pdf_sha256,
        "code": "OE-2026-0001",
        "participants_count": 3,
        "data_root": ROOT_HEX,
        "order_salt": SALT_HEX,
        "required_signatures": 2,
        "pdf_uri": "orders/oe-1.pdf",
        "pdf_sha256": "11" * 32,
    }
    kwargs.update(overrides)
    return kwargs


def _order(**overrides) -> IssuanceOrder:
    _, enrollment, version = _base()
    return IssuanceOrder.objects.create(**_order_kwargs(enrollment, version, **overrides))


def _signer(dni="11111111", name="Ana Pérez") -> Signer:
    return Signer.objects.create(dni=dni, full_name=name)


# --- INV-16: Signer ----------------------------------------------------------------------


@pytest.mark.inv("INV-16")
def test_signer_dni_is_unique_in_database():
    _signer("11111111")
    with pytest.raises(IntegrityError), transaction.atomic():
        _signer("11111111", "Otra Persona")


@pytest.mark.inv("INV-16")
@pytest.mark.parametrize("dni", ["1234567", "123456789", "1234567a", ""])
def test_signer_dni_must_have_eight_digits_in_database(dni):
    with pytest.raises(DatabaseError), transaction.atomic():
        Signer.objects.create(dni=dni, full_name="X")


@pytest.mark.inv("INV-16")
@pytest.mark.parametrize("fingerprint", ["abc", "z" * 64, "AB" * 32])
def test_signer_fingerprint_must_be_empty_or_lowercase_sha256_hex(fingerprint):
    with pytest.raises(IntegrityError), transaction.atomic():
        Signer.objects.create(dni="22222222", full_name="X", certificate_fingerprint=fingerprint)


@pytest.mark.inv("INV-16")
def test_signer_accepts_empty_or_valid_fingerprint():
    Signer.objects.create(dni="22222222", full_name="X")
    Signer.objects.create(dni="33333333", full_name="Y", certificate_fingerprint=FINGERPRINT)


# --- INV-15: orden ----------------------------------------------------------------------


@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("value", [0, 5, 9])
def test_order_required_signatures_must_be_between_one_and_four_in_database(value):
    with pytest.raises(IntegrityError), transaction.atomic():
        _order(required_signatures=value)


@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("value", [1, 2, 3, 4])
def test_order_accepts_required_signatures_in_range(value):
    assert _order(required_signatures=value).required_signatures == value


@pytest.mark.inv("INV-15")
def test_order_needs_at_least_one_participant_and_a_valid_root_and_salt():
    with pytest.raises(IntegrityError), transaction.atomic():
        _order(participants_count=0)
    with pytest.raises(IntegrityError), transaction.atomic():
        _order(data_root="xyz")
    with pytest.raises(IntegrityError), transaction.atomic():
        _order(order_salt="ab" * 8)  # 8 bytes: menos que el mínimo de 16


@pytest.mark.inv("INV-15")
def test_order_code_is_unique():
    _order(code="OE-2026-0001")
    with pytest.raises(IntegrityError), transaction.atomic():
        _order(code="OE-2026-0001")


@pytest.mark.inv("INV-15")
@pytest.mark.parametrize(
    "field",
    ["data_root", "order_salt", "participants_count", "required_signatures", "pdf_sha256", "code"],
)
def test_order_committed_fields_are_immutable_in_database(field):
    order = _order()
    value = {
        "data_root": "99" * 32,
        "order_salt": "99" * 16,
        "participants_count": 99,
        "required_signatures": 3,
        "pdf_sha256": "99" * 32,
        "code": "OE-2026-9999",
    }[field]
    with pytest.raises(DatabaseError, match="issuance_order_immutable"), transaction.atomic():
        IssuanceOrder.objects.filter(id=order.id).update(**{field: value})


@pytest.mark.inv("INV-15")
def test_order_can_be_voided_once_but_not_reopened_or_deleted():
    order = _order()
    IssuanceOrder.objects.filter(id=order.id).update(voided_at=NOW, void_reason="Cambió la lista")
    with pytest.raises(DatabaseError, match="issuance_order_immutable"), transaction.atomic():
        IssuanceOrder.objects.filter(id=order.id).update(voided_at=None)
    with pytest.raises(DatabaseError, match="issuance_order_immutable"), transaction.atomic():
        IssuanceOrder.objects.filter(id=order.id).delete()


@pytest.mark.inv("INV-15")
def test_slot_number_is_unique_per_order_and_between_one_and_four():
    order = _order()
    OrderSlot.objects.create(order=order, number=1, role="Director")
    with pytest.raises(IntegrityError), transaction.atomic():
        OrderSlot.objects.create(order=order, number=1, role="Otro")
    with pytest.raises(IntegrityError), transaction.atomic():
        OrderSlot.objects.create(order=order, number=5, role="Otro")


def _signature_kwargs(order, slot, signer, **overrides):
    kwargs = {
        "order": order,
        "slot": slot,
        "signer": signer,
        "pdf_uri": "orders/oe-1-s1.pdf",
        "pdf_sha256": "22" * 32,
        "certificate_serial": "4FB315EB",
        "certificate_fingerprint": FINGERPRINT,
        "signed_at": NOW,
        "signed_at_source": "system",
        "revocation_checked_at": NOW,
        "revocation_method": "ocsp",
    }
    kwargs.update(overrides)
    return kwargs


@pytest.mark.inv("INV-15")
def test_a_slot_has_at_most_one_signature_and_a_signer_signs_once_per_order():
    order = _order()
    slot1 = OrderSlot.objects.create(order=order, number=1)
    slot2 = OrderSlot.objects.create(order=order, number=2)
    ana, luis = _signer("11111111"), _signer("22222222", "Luis")
    OrderSignature.objects.create(**_signature_kwargs(order, slot1, ana))
    with pytest.raises(IntegrityError), transaction.atomic():
        OrderSignature.objects.create(**_signature_kwargs(order, slot1, luis))
    with pytest.raises(IntegrityError), transaction.atomic():
        OrderSignature.objects.create(**_signature_kwargs(order, slot2, ana))


@pytest.mark.inv("INV-15")
def test_signature_is_insert_only_in_database():
    order = _order()
    slot = OrderSlot.objects.create(order=order, number=1)
    signature = OrderSignature.objects.create(**_signature_kwargs(order, slot, _signer()))
    with pytest.raises(DatabaseError, match="order_signature_immutable"), transaction.atomic():
        OrderSignature.objects.filter(id=signature.id).update(pdf_sha256="33" * 32)
    with pytest.raises(DatabaseError, match="order_signature_immutable"), transaction.atomic():
        OrderSignature.objects.filter(id=signature.id).delete()


@pytest.mark.inv("INV-15")
def test_signature_time_source_and_revocation_method_are_restricted():
    order = _order()
    slot = OrderSlot.objects.create(order=order, number=1)
    with pytest.raises(IntegrityError), transaction.atomic():
        OrderSignature.objects.create(
            **_signature_kwargs(order, slot, _signer(), signed_at_source="signer")
        )
    with pytest.raises(IntegrityError), transaction.atomic():
        OrderSignature.objects.create(
            **_signature_kwargs(order, slot, _signer("44444444"), revocation_method="guess")
        )


# --- Certificate ligado a la orden -------------------------------------------------------


@pytest.mark.inv("INV-15")
def test_certificate_without_order_keeps_working_and_has_no_proof():
    certificate, _, _ = _base()
    assert (certificate.order_id, certificate.order_leaf_index, certificate.order_proof) == (
        None,
        None,
        None,
    )


@pytest.mark.inv("INV-15")
def test_certificate_order_fields_are_all_or_none():
    certificate, enrollment, version = _base()
    order = IssuanceOrder.objects.create(**_order_kwargs(enrollment, version))
    with pytest.raises(IntegrityError), transaction.atomic():
        Certificate.objects.filter(id=certificate.id).update(order=order)
    with pytest.raises(IntegrityError), transaction.atomic():
        Certificate.objects.filter(id=certificate.id).update(order_leaf_index=0)
    Certificate.objects.filter(id=certificate.id).update(
        order=order, order_leaf_index=0, order_proof=["aa" * 32, "bb" * 32]
    )
    certificate.refresh_from_db()
    assert certificate.order_proof == ["aa" * 32, "bb" * 32]


@pytest.mark.inv("INV-15")
def test_certificate_accepts_empty_proof_for_a_single_participant_order():
    certificate, enrollment, version = _base()
    order = IssuanceOrder.objects.create(**_order_kwargs(enrollment, version, participants_count=1))
    Certificate.objects.filter(id=certificate.id).update(
        order=order, order_leaf_index=0, order_proof=[]
    )
    certificate.refresh_from_db()
    assert certificate.order_proof == []


# --- Modo de emisión (RN-26.1) -----------------------------------------------------------


def test_signed_order_is_not_required_by_default():
    repository = get_repository("institution_settings")
    assert repository.signed_order_required() is False
    assert InstitutionSettings._meta.get_field("signed_order_required").default is False


def test_signed_order_requirement_can_be_turned_on_and_off_keeping_identity():
    repository = get_repository("institution_settings")
    repository.set_signed_order_required(True)
    assert repository.signed_order_required() is True
    repository.set_signed_order_required(False)
    assert repository.signed_order_required() is False
    assert InstitutionSettings.objects.count() == 1


# --- Repositorio de firmantes ------------------------------------------------------------


def test_signer_repository_adds_finds_and_lists_active_dnis():
    repository = get_repository("signer")
    repository.add(dni="11111111", full_name="Ana Pérez")
    repository.add(dni="22222222", full_name="Luis Soto", certificate_fingerprint=FINGERPRINT)
    assert repository.find_by_dni("22222222").certificate_fingerprint == FINGERPRINT
    assert repository.find_by_dni("99999999") is None
    assert repository.active_dnis() == {"11111111", "22222222"}


@pytest.mark.inv("INV-16")
def test_signer_repository_translates_duplicate_dni_to_domain_error():
    repository = get_repository("signer")
    repository.add(dni="11111111", full_name="Ana Pérez")
    with pytest.raises(DomainError) as exc:
        repository.add(dni="11111111", full_name="Otra")
    assert exc.value.code == "signer_already_registered"


@pytest.mark.inv("INV-16")
def test_signer_repository_validates_dni_before_touching_the_database():
    with pytest.raises(DomainError) as exc:
        get_repository("signer").add(dni="123", full_name="X")
    assert exc.value.code == "invalid_dni"


@pytest.mark.inv("INV-16")
def test_deactivated_signer_is_no_longer_authorized_but_keeps_history():
    repository = get_repository("signer")
    repository.add(dni="11111111", full_name="Ana Pérez")
    repository.add(dni="22222222", full_name="Luis Soto")
    repository.deactivate("11111111")
    assert repository.active_dnis() == {"22222222"}
    assert repository.find_by_dni("11111111") is not None


# --- Repositorio de órdenes --------------------------------------------------------------


def _create_order_through_repository(base=None, **overrides):
    """`base` reutiliza promoción y plantilla cuando una prueba crea más de una orden."""
    _, enrollment, version = base or _base()
    kwargs = {
        "enrollment_id": enrollment.id,
        "template_version_id": version.id,
        "template_version_sha256": version.pdf_sha256,
        "code": "OE-2026-0001",
        "participants_count": 3,
        "data_root": ROOT_HEX,
        "order_salt": SALT_HEX,
        "required_signatures": 2,
        "slots": [
            {"number": 1, "role": "Director", "designated_dni": None},
            {"number": 2, "role": "Decano", "designated_dni": None},
        ],
        "pdf_uri": "orders/oe-1.pdf",
        "pdf_sha256": "11" * 32,
    }
    kwargs.update(overrides)
    return get_repository("issuance_order").create(**kwargs)


@pytest.mark.inv("INV-15")
def test_order_repository_creates_order_with_its_slots():
    order = _create_order_through_repository()
    stored = get_repository("issuance_order").get(order.id)
    assert stored.code == "OE-2026-0001"
    assert list(stored.slots.order_by("number").values_list("number", "role")) == [
        (1, "Director"),
        (2, "Decano"),
    ]
    assert get_repository("issuance_order").get("00000000-0000-0000-0000-000000000000") is None


@pytest.mark.inv("INV-15")
def test_order_repository_slots_must_match_required_signatures():
    base = _base()
    with pytest.raises(DomainError) as exc:
        _create_order_through_repository(base, slots=[{"number": 1, "role": "Director"}])
    assert exc.value.code == "invalid_required_signatures"
    with pytest.raises(DomainError) as exc:
        _create_order_through_repository(base, required_signatures=5, slots=[])
    assert exc.value.code == "invalid_required_signatures"


@pytest.mark.inv("INV-15")
def test_order_repository_translates_duplicate_code_to_domain_error():
    base = _base()
    _create_order_through_repository(base, code="OE-2026-0001")
    with pytest.raises(DomainError) as exc:
        _create_order_through_repository(base, code="OE-2026-0001")
    assert exc.value.code == "order_code_already_exists"


def _sign(order, slot_number, dni, **overrides):
    kwargs = {
        "order_id": order.id,
        "slot_number": slot_number,
        "signer_dni": dni,
        "pdf_uri": f"orders/oe-1-s{slot_number}.pdf",
        "pdf_sha256": f"{slot_number}{slot_number}" * 32,
        "certificate_serial": "4FB315EB",
        "certificate_fingerprint": FINGERPRINT,
        "signed_at": NOW,
        "signed_at_source": "system",
        "revocation_checked_at": NOW,
        "revocation_method": "ocsp",
    }
    kwargs.update(overrides)
    return get_repository("issuance_order").add_signature(**kwargs)


@pytest.mark.inv("INV-15")
def test_order_repository_tracks_signed_slots_signers_and_latest_pdf():
    signers = get_repository("signer")
    signers.add(dni="11111111", full_name="Ana Pérez")
    signers.add(dni="22222222", full_name="Luis Soto")
    order = _create_order_through_repository()
    repository = get_repository("issuance_order")

    assert repository.signed_slots(order.id) == []
    assert repository.latest_pdf(order.id) == ("orders/oe-1.pdf", "11" * 32)

    _sign(order, 1, "11111111")
    assert repository.signed_slots(order.id) == [1]
    assert repository.signed_by(order.id) == ["11111111"]
    assert repository.latest_pdf(order.id) == ("orders/oe-1-s1.pdf", "11" * 32)

    _sign(order, 2, "22222222")
    assert repository.signed_slots(order.id) == [1, 2]
    assert repository.latest_pdf(order.id) == ("orders/oe-1-s2.pdf", "22" * 32)


@pytest.mark.inv("INV-15")
def test_order_repository_translates_race_conditions_to_domain_errors():
    signers = get_repository("signer")
    signers.add(dni="11111111", full_name="Ana Pérez")
    signers.add(dni="22222222", full_name="Luis Soto")
    order = _create_order_through_repository()
    _sign(order, 1, "11111111")

    with pytest.raises(DomainError) as exc:
        _sign(order, 1, "22222222")  # otro firmante llegó al mismo espacio
    assert exc.value.code == "signature_slot_out_of_order"

    with pytest.raises(DomainError) as exc:
        _sign(order, 2, "11111111")  # el mismo firmante en otro espacio
    assert exc.value.code == "signer_already_signed"


@pytest.mark.inv("INV-16")
def test_order_repository_rejects_unknown_slot_or_unregistered_signer():
    get_repository("signer").add(dni="11111111", full_name="Ana Pérez")
    order = _create_order_through_repository()
    with pytest.raises(DomainError) as exc:
        _sign(order, 3, "11111111")
    assert exc.value.code == "signature_slot_out_of_order"
    with pytest.raises(DomainError) as exc:
        _sign(order, 1, "99999999")
    assert exc.value.code == "signer_not_authorized"


@pytest.mark.inv("INV-15")
def test_order_repository_voids_an_order_and_reports_it():
    order = _create_order_through_repository()
    repository = get_repository("issuance_order")
    assert repository.get(order.id).voided_at is None
    repository.void(order.id, reason="Cambió la lista de participantes", at=NOW)
    stored = repository.get(order.id)
    assert stored.voided_at == NOW
    assert stored.void_reason == "Cambió la lista de participantes"


# --- Lectura para el servicio (T-273) ---------------------------------------------------


@pytest.mark.inv("INV-15")
def test_order_repository_lists_slots_in_order_with_their_designated_dni():
    signer = _signer("22222222", "Luis Soto")
    order = _create_order_through_repository(
        slots=[
            {"number": 1, "role": "Director", "designated_dni": None},
            {"number": 2, "role": "Decano", "designated_dni": "22222222"},
        ]
    )
    assert get_repository("issuance_order").slots(order.id) == [
        {"number": 1, "role": "Director", "designated_dni": None},
        {"number": 2, "role": "Decano", "designated_dni": signer.dni},
    ]


@pytest.mark.inv("INV-15")
def test_pending_order_id_returns_the_unsigned_non_void_order_of_the_enrollment():
    repo = get_repository("issuance_order")
    base = _base()
    assert repo.pending_order_id(base[1].id) is None
    order = _create_order_through_repository(base)
    assert repo.pending_order_id(base[1].id) == order.id


@pytest.mark.inv("INV-15")
def test_pending_order_id_ignores_voided_and_fully_signed_orders():
    repo = get_repository("issuance_order")
    base = _base()
    voided = _create_order_through_repository(base, code="OE-2026-0001")
    repo.void(voided.id, reason="cambió la lista", at=NOW)
    assert repo.pending_order_id(base[1].id) is None

    signed = _create_order_through_repository(base, code="OE-2026-0002", required_signatures=1,
                                              slots=[{"number": 1, "role": "", "designated_dni": None}])
    _signer("33333333", "Ana")
    repo.add_signature(
        order_id=signed.id, slot_number=1, signer_dni="33333333", pdf_uri="orders/s1.pdf",
        pdf_sha256="22" * 32, certificate_serial="AB", certificate_fingerprint=FINGERPRINT,
        signed_at=NOW, signed_at_source="system", revocation_checked_at=NOW, revocation_method="crl",
    )
    assert repo.pending_order_id(base[1].id) is None
