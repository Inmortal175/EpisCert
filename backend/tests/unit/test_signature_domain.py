"""Dominio de firma digital con DNIe (RF-26, INV-15, INV-16). Pruebas puras, sin Django."""
from datetime import UTC, datetime, timedelta

import pytest

from apps.domain.exceptions import DomainError
from apps.domain.signing.rules import (
    MAX_REQUIRED_SIGNATURES,
    MIN_REQUIRED_SIGNATURES,
    SignatureProfile,
    SignatureStatus,
    SignerCertificateInfo,
    ensure_signer_authorized,
    ensure_slot_can_be_signed,
    public_signature_fields,
    resolve_signed_at,
    signature_status_for,
    signer_dni_from_subject,
    validate_dni,
    validate_required_signatures,
    validate_signature_profile,
    validate_signer_certificate,
)

NOW = datetime(2026, 12, 13, 15, 0, tzinfo=UTC)


def _cert(**overrides) -> SignerCertificateInfo:
    base = {
        "dni": "12345678",
        "not_before": NOW - timedelta(days=100),
        "not_after": NOW + timedelta(days=900),
        "non_repudiation": True,
        "issuer_trusted": True,
        "revoked": False,
    }
    base.update(overrides)
    return SignerCertificateInfo(**base)


def _profile(**overrides) -> SignatureProfile:
    base = {
        "sub_filter": "ETSI.CAdES.detached",
        "digest_algorithm": "sha256",
        "rsa_bits": 2048,
        "has_signing_certificate_v2": True,
    }
    base.update(overrides)
    return SignatureProfile(**base)


# --- RN-26.16: de 1 a 4 firmas requeridas -------------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_required_signatures_bounds_are_one_to_four():
    assert (MIN_REQUIRED_SIGNATURES, MAX_REQUIRED_SIGNATURES) == (1, 4)


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("value", [1, 2, 3, 4])
def test_validate_required_signatures_accepts_values_in_range(value):
    assert validate_required_signatures(value) == value


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("value", [0, -1, 5, 100])
def test_validate_required_signatures_rejects_out_of_range(value):
    with pytest.raises(DomainError) as exc:
        validate_required_signatures(value)
    assert exc.value.code == "invalid_required_signatures"
    assert "1" in str(exc.value) and "4" in str(exc.value)


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("value", [True, 2.0, "2", None])
def test_validate_required_signatures_rejects_non_integers(value):
    with pytest.raises(DomainError) as exc:
        validate_required_signatures(value)
    assert exc.value.code == "invalid_required_signatures"


# --- RN-26.19: estado según firmas presentes ---------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.parametrize(
    ("signed", "required", "expected"),
    [
        (0, 1, SignatureStatus.UNSIGNED),
        (1, 1, SignatureStatus.SIGNED),
        (0, 3, SignatureStatus.UNSIGNED),
        (1, 3, SignatureStatus.PARTIALLY_SIGNED),
        (2, 3, SignatureStatus.PARTIALLY_SIGNED),
        (3, 3, SignatureStatus.SIGNED),
        (4, 4, SignatureStatus.SIGNED),
    ],
)
def test_signature_status_for_counts_signed_against_required(signed, required, expected):
    assert signature_status_for(signed, required) is expected


@pytest.mark.rf("RF-26")
def test_signature_status_for_rejects_more_signatures_than_required():
    with pytest.raises(DomainError) as exc:
        signature_status_for(3, 2)
    assert exc.value.code == "signature_count_exceeds_required"


# --- RN-26.18 / INV-15: orden, repetidos y orden ya autorizada ---------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_ensure_slot_can_be_signed_accepts_next_slot_in_order():
    ensure_slot_can_be_signed(signed_slots=[1, 2], slot=3, required=4, signer_dni="11111111", signed_by=[])


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_ensure_slot_can_be_signed_accepts_first_slot_when_nothing_is_signed():
    ensure_slot_can_be_signed(signed_slots=[], slot=1, required=2, signer_dni="11111111", signed_by=[])


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("slot", [1, 4])
def test_ensure_slot_can_be_signed_rejects_repeated_or_skipped_slot(slot):
    with pytest.raises(DomainError) as exc:
        ensure_slot_can_be_signed(
            signed_slots=[1, 2], slot=slot, required=4, signer_dni="11111111", signed_by=[]
        )
    assert exc.value.code == "signature_slot_out_of_order"


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("slot", [0, 5, -1])
def test_ensure_slot_can_be_signed_rejects_slot_outside_required_range(slot):
    with pytest.raises(DomainError) as exc:
        ensure_slot_can_be_signed(
            signed_slots=[], slot=slot, required=4, signer_dni="11111111", signed_by=[]
        )
    assert exc.value.code == "signature_slot_out_of_order"


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_ensure_slot_can_be_signed_rejects_authorized_order():
    with pytest.raises(DomainError) as exc:
        ensure_slot_can_be_signed(
            signed_slots=[1, 2], slot=3, required=2, signer_dni="11111111", signed_by=["a", "b"]
        )
    assert exc.value.code == "order_already_authorized"


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_ensure_slot_can_be_signed_rejects_same_signer_in_two_slots():
    with pytest.raises(DomainError) as exc:
        ensure_slot_can_be_signed(
            signed_slots=[1],
            slot=2,
            required=3,
            signer_dni="11111111",
            signed_by=["11111111"],
        )
    assert exc.value.code == "signer_already_signed"


# --- INV-16: firmante autorizado ---------------------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
def test_ensure_signer_authorized_accepts_registered_dni():
    ensure_signer_authorized("12345678", authorized_dnis={"12345678", "87654321"})


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
def test_ensure_signer_authorized_rejects_unregistered_dni():
    with pytest.raises(DomainError) as exc:
        ensure_signer_authorized("99999999", authorized_dnis={"12345678"})
    assert exc.value.code == "signer_not_authorized"


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
def test_ensure_signer_authorized_respects_designated_signer_of_the_slot():
    ensure_signer_authorized("12345678", authorized_dnis={"12345678", "87654321"}, designated="12345678")
    with pytest.raises(DomainError) as exc:
        ensure_signer_authorized("87654321", authorized_dnis={"12345678", "87654321"}, designated="12345678")
    assert exc.value.code == "signer_not_designated"


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
@pytest.mark.parametrize("dni", ["1234567", "123456789", "1234567a", "", " 12345678", "12 45678"])
def test_validate_dni_rejects_malformed_values(dni):
    with pytest.raises(DomainError) as exc:
        validate_dni(dni)
    assert exc.value.code == "invalid_dni"


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
def test_validate_dni_accepts_eight_digits():
    assert validate_dni("00123456") == "00123456"


# --- RN-26.6: validez del certificado del firmante ---------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
def test_validate_signer_certificate_accepts_valid_certificate():
    validate_signer_certificate(_cert(), now=NOW)


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
@pytest.mark.parametrize(
    "overrides",
    [
        {"not_after": NOW - timedelta(seconds=1)},
        {"not_before": NOW + timedelta(seconds=1)},
        {"non_repudiation": False},
        {"issuer_trusted": False},
        {"revoked": True},
    ],
    ids=["expired", "not_yet_valid", "no_non_repudiation", "untrusted_issuer", "revoked"],
)
def test_validate_signer_certificate_rejects_invalid_certificate(overrides):
    with pytest.raises(DomainError) as exc:
        validate_signer_certificate(_cert(**overrides), now=NOW)
    assert exc.value.code == "signer_certificate_invalid"


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
def test_validate_signer_certificate_rejects_unknown_revocation_by_default():
    with pytest.raises(DomainError) as exc:
        validate_signer_certificate(_cert(revoked=None), now=NOW)
    assert exc.value.code == "signer_revocation_unknown"


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
def test_validate_signer_certificate_tolerates_unknown_revocation_only_when_configured():
    validate_signer_certificate(_cert(revoked=None), now=NOW, tolerate_unknown_revocation=True)
    with pytest.raises(DomainError) as exc:
        validate_signer_certificate(
            _cert(revoked=True), now=NOW, tolerate_unknown_revocation=True
        )
    assert exc.value.code == "signer_certificate_invalid"


@pytest.mark.rf("RF-26")
def test_validate_signer_certificate_requires_timezone_aware_now():
    with pytest.raises(ValueError):
        validate_signer_certificate(_cert(), now=datetime(2026, 12, 13, 15, 0))


# --- RN-26.25: perfil de firma aceptado --------------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.parametrize("sub_filter", ["ETSI.CAdES.detached", "adbe.pkcs7.detached"])
@pytest.mark.parametrize("digest", ["sha256", "sha384", "sha512"])
def test_validate_signature_profile_accepts_reniec_profile(sub_filter, digest):
    validate_signature_profile(_profile(sub_filter=sub_filter, digest_algorithm=digest))


@pytest.mark.rf("RF-26")
@pytest.mark.parametrize(
    "overrides",
    [
        {"sub_filter": "adbe.pkcs7.sha1"},
        {"sub_filter": "ETSI.RFC3161"},
        {"digest_algorithm": "sha1"},
        {"digest_algorithm": "md5"},
        {"rsa_bits": 1024},
        {"has_signing_certificate_v2": False},
    ],
    ids=["sha1_subfilter", "timestamp_subfilter", "sha1", "md5", "rsa1024", "no_signing_cert_v2"],
)
def test_validate_signature_profile_rejects_weak_or_unknown_profile(overrides):
    with pytest.raises(DomainError) as exc:
        validate_signature_profile(_profile(**overrides))
    assert exc.value.code == "signature_profile_unsupported"


# --- RN-26.26: hora de la firma ----------------------------------------------------------


@pytest.mark.rf("RF-26")
def test_resolve_signed_at_uses_import_time_without_signing_time_or_timestamp():
    imported = NOW
    assert resolve_signed_at(signing_time=None, tsa_time=None, imported_at=imported) == (
        imported,
        "system",
    )


@pytest.mark.rf("RF-26")
def test_resolve_signed_at_prefers_valid_timestamp_over_everything():
    tsa = NOW - timedelta(hours=2)
    assert resolve_signed_at(
        signing_time=NOW - timedelta(hours=5), tsa_time=tsa, imported_at=NOW
    ) == (tsa, "tsa")


@pytest.mark.rf("RF-26")
def test_resolve_signed_at_never_trusts_a_signing_time_without_timestamp():
    # `signingTime` lo declara el firmante: no prueba la fecha, se usa la de importación.
    assert resolve_signed_at(
        signing_time=NOW - timedelta(days=30), tsa_time=None, imported_at=NOW
    ) == (NOW, "system")


# --- RN-26.28: la vista pública no filtra datos del equipo -------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.rnf("RNF-46")
def test_public_signature_fields_drops_location_contact_and_machine_data():
    raw = {
        "signer_name": "Persona de Prueba",
        "role": "Director",
        "signed_at": "2026-12-13T15:00:00+00:00",
        "slot": 1,
        "Location": "EQUIPO:usuario:192.168.1.40:AA11BB22CC33:ReFirmaPDF1.6",
        "ContactInfo": "ReFirma PDF 1.6",
        "signer_dni": "12345678",
        "certificate_serial": "4FB3",
    }
    assert public_signature_fields(raw) == {
        "signer_name": "Persona de Prueba",
        "role": "Director",
        "signed_at": "2026-12-13T15:00:00+00:00",
        "slot": 1,
    }


# --- DNI del certificado de RENIEC (RN-26.8) ---------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
@pytest.mark.parametrize("serial", ["PNOPE-87654321", "IDCPE-12345678", "PNOPE-00000001"])
def test_signer_dni_from_subject_reads_the_national_id_of_the_serial_number(serial):
    assert signer_dni_from_subject(serial) == serial.split("-")[1]


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-16")
@pytest.mark.parametrize(
    "serial",
    [None, "", "PASPE-12345678", "PNOPE-1234567", "PNOPE-123456789", "xPNOPE-12345678",
     "PNOPE-1234567a", "PNOPE-12345678\n", "12345678", "PNOES-12345678"],
)
def test_signer_dni_from_subject_rejects_anything_else(serial):
    assert signer_dni_from_subject(serial) is None
