"""Verificador PAdES con pyHanko (RF-26, INV-15). Comprueba integridad, cobertura y perfil.

No decide la confianza del certificado ni su revocación (T-272): solo informa lo que la firma
contiene. Todo fallo se traduce a `DomainError` sin exponer trazas.
"""
import hashlib
import io
import logging

from asn1crypto import x509 as asn1_x509
from pyhanko.pdf_utils.misc import PdfReadError
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign.validation import pdf_embedded, validate_pdf_signature
from pyhanko.sign.validation.status import SignatureCoverageLevel
from pyhanko_certvalidator import ValidationContext

from apps.domain.exceptions import DomainError
from apps.domain.signing.rules import (
    SignatureProfile,
    signer_dni_from_subject,
    validate_signature_profile,
)
from apps.domain.signing.verification import SignatureReport

logger = logging.getLogger(__name__)

def _NO_TRUST_CONTEXT() -> ValidationContext:
    """Sin raíces del sistema ni red: aquí solo importa la integridad (la confianza es de T-272)."""
    return ValidationContext(trust_roots=[], allow_fetching=False)


_PARSE_ERRORS = (PdfReadError, ValueError, KeyError, TypeError, IndexError, AttributeError)


def _reader(data: bytes) -> PdfFileReader:
    try:
        return PdfFileReader(io.BytesIO(data), strict=False)
    except _PARSE_ERRORS as exc:
        logger.info("PDF ilegible: %s", type(exc).__name__)
        raise DomainError("invalid_pdf", "El archivo no es un PDF legible.") from exc


def _signatures(reader: PdfFileReader, label: str) -> list[pdf_embedded.EmbeddedPdfSignature]:
    try:
        return list(reader.embedded_regular_signatures)
    except _PARSE_ERRORS as exc:
        logger.info("Firmas ilegibles en %s: %s", label, type(exc).__name__)
        raise DomainError("invalid_pdf", "El archivo no es un PDF legible.") from exc


def _profile(sig: pdf_embedded.EmbeddedPdfSignature) -> SignatureProfile:
    signer_info = sig.signer_info
    signed_attrs = signer_info["signed_attrs"]
    attribute_types = (
        {attr["type"].native for attr in signed_attrs} if signed_attrs.native is not None else set()
    )
    cert = sig.signer_cert
    public_key = cert.public_key
    rsa_bits = public_key.bit_size if public_key.algorithm == "rsa" else 0
    sub_filter = str(sig.sig_object.get("/SubFilter", "")).lstrip("/")
    return SignatureProfile(
        sub_filter=sub_filter,
        digest_algorithm=signer_info["digest_algorithm"]["algorithm"].native,
        rsa_bits=rsa_bits,
        has_signing_certificate_v2="signing_certificate_v2" in attribute_types,
    )


def _name(cert: asn1_x509.Certificate) -> str:
    subject = cert.subject.native
    given = subject.get("given_name", "")
    surname = subject.get("surname", "")
    full = " ".join(part for part in (given, surname) if part)
    return full or subject.get("common_name", "")


class PadesOrderSignatureVerifier:
    def verify(
        self, *, previous_pdf: bytes, signed_pdf: bytes, previous_signature_count: int
    ) -> SignatureReport:
        previous_reader = _reader(previous_pdf)
        if not signed_pdf.startswith(previous_pdf):
            raise DomainError(
                "signed_pdf_not_derived_from_order",
                "El PDF firmado no corresponde a la orden guardada.",
            )
        signed_reader = _reader(signed_pdf)
        signatures = _signatures(signed_reader, "firmado")
        expected = previous_signature_count + 1
        if len(_signatures(previous_reader, "previo")) != previous_signature_count:
            raise DomainError(
                "signature_count_mismatch", "La cantidad de firmas previas no coincide."
            )
        if len(signatures) < expected:
            raise DomainError("signature_missing", "El PDF no contiene una firma nueva.")
        if len(signatures) > expected:
            raise DomainError(
                "signature_count_mismatch", "El PDF contiene más firmas de las esperadas."
            )
        for sig in signatures:
            self._check_integrity(sig)
        newest = signatures[-1]
        if newest.evaluate_signature_coverage() != SignatureCoverageLevel.ENTIRE_FILE:
            raise DomainError(
                "signature_not_covering_document",
                "La firma no cubre todo el documento (hay contenido posterior).",
            )
        profile = _profile(newest)
        validate_signature_profile(profile)
        return self._report(newest, profile)

    @staticmethod
    def _check_integrity(sig: pdf_embedded.EmbeddedPdfSignature) -> None:
        try:
            status = validate_pdf_signature(
                sig, signer_validation_context=_NO_TRUST_CONTEXT(), skip_diff=True
            )
        except Exception as exc:  # noqa: BLE001 - toda falla de parseo CMS es una firma inválida
            logger.info("No se pudo calcular la integridad: %s", type(exc).__name__)
            raise DomainError("signature_invalid", "La firma digital no es íntegra.") from exc
        if not (status.valid and status.intact):
            raise DomainError("signature_invalid", "La firma digital no es íntegra.")

    @staticmethod
    def _report(sig: pdf_embedded.EmbeddedPdfSignature, profile: SignatureProfile) -> SignatureReport:
        cert = sig.signer_cert
        der = cert.dump()
        serial = cert.subject.native.get("serial_number")
        key_usage = cert.key_usage_value.native if cert.key_usage_value is not None else []
        others = tuple(c.dump() for c in sig.other_embedded_certs if c.dump() != der)
        return SignatureReport(
            profile=profile,
            signer_dni=signer_dni_from_subject(serial),
            signer_name=_name(cert),
            signer_certificate_der=der,
            certificate_fingerprint=hashlib.sha256(der).hexdigest(),
            certificate_serial=format(cert.serial_number, "X"),
            non_repudiation="non_repudiation" in key_usage or "content_commitment" in key_usage,
            not_before=cert["tbs_certificate"]["validity"]["not_before"].native,
            not_after=cert["tbs_certificate"]["validity"]["not_after"].native,
            chain_certificates_der=others,
            timestamp_time=None,
        )
