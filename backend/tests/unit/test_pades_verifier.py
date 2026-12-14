"""Verificador de la firma PAdES de la orden (RF-26, INV-15, INV-16, RN-26.5, RN-26.7, RN-26.25).

Solo verifica integridad, cobertura, perfil y emparejamiento por prefijo; la cadena de confianza
y la revocación son de T-272. Los PDFs firmados son sintéticos (`_signing_fixtures`).
"""
import hashlib
from datetime import date

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from pyhanko.sign import fields

from apps.domain.exceptions import DomainError
from apps.domain.signing.order_pdf import OrderPdfContent, OrderPdfSlot, render_issuance_order_pdf
from apps.infrastructure.signing.pades_verifier import PadesOrderSignatureVerifier
from tests.unit._signing_fixtures import Identity, make_ca, make_identity, sign_pdf

pytestmark = [pytest.mark.rf("RF-26")]


@pytest.fixture(scope="module")
def ca():
    return make_ca()


@pytest.fixture(scope="module")
def ana(ca) -> Identity:
    return make_identity("12345678", given_name="Ana", surname="PRUEBA LOPEZ", ca=ca)


@pytest.fixture(scope="module")
def luis(ca) -> Identity:
    return make_identity("87654321", given_name="Luis", surname="SOTO DEMO", ca=ca)


@pytest.fixture(scope="module")
def order_pdf() -> bytes:
    return render_issuance_order_pdf(
        OrderPdfContent(
            entity_name="Entidad de Prueba",
            order_code="OE-2026-0001",
            enrollment_name="Promoción de prueba",
            certificate_type_name="Curso de prueba",
            template_version_id="01a27171-3043-70c8-a10c-ac21aa2763d3",
            template_version_sha256="cd" * 32,
            participants_count=3,
            data_root="ab" * 32,
            created_on=date(2026, 12, 13),
            slots=(OrderPdfSlot(number=1, role="Director"), OrderPdfSlot(number=2, role="Decano")),
        )
    )


@pytest.fixture(scope="module")
def signed_by_ana(order_pdf, ana) -> bytes:
    return sign_pdf(order_pdf, ana, field_name="Firma1")


def _verify(previous: bytes, signed: bytes, count: int = 0):
    return PadesOrderSignatureVerifier().verify(
        previous_pdf=previous, signed_pdf=signed, previous_signature_count=count
    )


def _code(previous: bytes, signed: bytes, count: int = 0) -> str:
    with pytest.raises(DomainError) as exc:
        _verify(previous, signed, count)
    return exc.value.code


def _der(certificate: x509.Certificate) -> bytes:
    return certificate.public_bytes(serialization.Encoding.DER)


# --- Firma válida ------------------------------------------------------------------------


@pytest.mark.inv("INV-15")
def test_verify_accepts_a_valid_signature_and_reports_its_profile(order_pdf, signed_by_ana):
    report = _verify(order_pdf, signed_by_ana)
    assert report.profile.sub_filter == "ETSI.CAdES.detached"
    assert report.profile.digest_algorithm == "sha256"
    assert report.profile.rsa_bits == 2048
    assert report.profile.has_signing_certificate_v2 is True


@pytest.mark.inv("INV-16")
def test_verify_reports_the_signer_identity_from_the_certificate(order_pdf, signed_by_ana, ana):
    report = _verify(order_pdf, signed_by_ana)
    assert report.signer_dni == "12345678"
    assert report.signer_name == "Ana PRUEBA LOPEZ"
    assert "12345678" not in report.signer_name  # el DNI no forma parte del nombre público
    assert report.signer_certificate_der == _der(ana.certificate)
    assert report.certificate_fingerprint == hashlib.sha256(_der(ana.certificate)).hexdigest()
    assert report.certificate_serial == format(ana.certificate.serial_number, "X")
    assert report.non_repudiation is True
    assert report.not_before == ana.certificate.not_valid_before_utc
    assert report.not_after == ana.certificate.not_valid_after_utc


def test_verify_returns_the_embedded_chain_for_the_trust_validation(order_pdf, ana):
    report = _verify(order_pdf, sign_pdf(order_pdf, ana, embed_roots=True))
    assert _der(ana.ca_certificate) in report.chain_certificates_der


def test_verify_reports_no_timestamp_when_the_signature_has_none(order_pdf, signed_by_ana):
    report = _verify(order_pdf, signed_by_ana)
    assert report.timestamp_time is None


@pytest.mark.inv("INV-15")
def test_verify_accepts_a_second_signature_on_top_of_the_first(order_pdf, signed_by_ana, luis):
    second = sign_pdf(signed_by_ana, luis, field_name="Firma2")
    report = _verify(signed_by_ana, second, count=1)
    assert report.signer_dni == "87654321"


# --- Cuántas firmas y sobre qué --------------------------------------------------------


@pytest.mark.inv("INV-15")
def test_verify_rejects_a_pdf_without_the_new_signature(order_pdf):
    assert _code(order_pdf, order_pdf) == "signature_missing"


@pytest.mark.inv("INV-15")
def test_verify_rejects_a_pdf_with_more_signatures_than_expected(order_pdf, signed_by_ana, luis):
    second = sign_pdf(signed_by_ana, luis, field_name="Firma2")
    assert _code(order_pdf, second, count=0) == "signature_count_mismatch"


@pytest.mark.inv("INV-15")
def test_verify_rejects_a_signed_pdf_that_is_not_derived_from_the_stored_one(
    order_pdf, signed_by_ana, ana
):
    other = render_issuance_order_pdf(
        OrderPdfContent(
            entity_name="Entidad de Prueba",
            order_code="OE-2026-0099",
            enrollment_name="Otra promoción",
            certificate_type_name="Curso de prueba",
            template_version_id="01a27171-3043-70c8-a10c-ac21aa2763d3",
            template_version_sha256="cd" * 32,
            participants_count=3,
            data_root="12" * 32,
            created_on=date(2026, 12, 13),
            slots=(OrderPdfSlot(number=1),),
        )
    )
    foreign = sign_pdf(other, ana)
    assert _code(order_pdf, foreign) == "signed_pdf_not_derived_from_order"


# --- Integridad (RN-26.7) ----------------------------------------------------------------


@pytest.mark.inv("INV-15")
def test_verify_rejects_a_pdf_altered_after_signing(order_pdf, signed_by_ana):
    tampered = bytearray(signed_by_ana)
    position = tampered.index(b"OE-2026-0001")
    tampered[position + 3] ^= 0x01  # cambia un byte del contenido que cubre la firma
    previous = bytes(tampered[: len(order_pdf)])  # el prefijo coincide: solo falla la integridad
    assert _code(previous, bytes(tampered)) == "signature_invalid"


@pytest.mark.inv("INV-15")
def test_verify_rejects_content_appended_after_the_signature(order_pdf, signed_by_ana):
    assert _code(order_pdf, signed_by_ana + b"\n%contenido agregado despues\n") == (
        "signature_not_covering_document"
    )


@pytest.mark.inv("INV-15")
def test_verify_rejects_a_previous_signature_that_no_longer_verifies(
    order_pdf, signed_by_ana, luis
):
    second = bytearray(sign_pdf(signed_by_ana, luis, field_name="Firma2"))
    position = second.index(b"OE-2026-0001")
    second[position + 3] ^= 0x01
    previous = bytes(second[: len(signed_by_ana)])
    assert _code(previous, bytes(second), count=1) == "signature_invalid"


# --- Perfil aceptado (RN-26.25) ----------------------------------------------------------


def test_verify_rejects_a_signature_with_a_weak_digest(order_pdf, ana):
    weak = sign_pdf(order_pdf, ana, md_algorithm="sha1")
    assert _code(order_pdf, weak) == "signature_profile_unsupported"


def test_verify_rejects_a_signer_key_shorter_than_2048_bits(order_pdf, ca):
    short = make_identity("11112222", key_size=1024, ca=ca)
    assert _code(order_pdf, sign_pdf(order_pdf, short)) == "signature_profile_unsupported"


def test_verify_accepts_the_adobe_detached_subfilter_when_the_profile_is_otherwise_valid(
    order_pdf, ana
):
    adobe = sign_pdf(order_pdf, ana, subfilter=fields.SigSeedSubFilter.ADOBE_PKCS7_DETACHED)
    assert _verify(order_pdf, adobe).profile.sub_filter == "adbe.pkcs7.detached"


# --- Lo que el verificador informa sin decidir ------------------------------------------


@pytest.mark.inv("INV-16")
def test_verify_reports_a_certificate_without_non_repudiation_for_the_domain_to_reject(
    order_pdf, ca
):
    weak_usage = make_identity("33334444", non_repudiation=False, ca=ca)
    report = _verify(order_pdf, sign_pdf(order_pdf, weak_usage))
    assert report.non_repudiation is False


# --- Entradas inválidas ------------------------------------------------------------------


@pytest.mark.parametrize("garbage", [b"", b"no es un pdf", b"%PDF-1.7\nbasura\n%%EOF\n"])
def test_verify_rejects_input_that_is_not_a_readable_pdf(order_pdf, garbage):
    assert _code(order_pdf, garbage) in {"invalid_pdf", "signed_pdf_not_derived_from_order"}
    assert _code(garbage, garbage) == "invalid_pdf"
