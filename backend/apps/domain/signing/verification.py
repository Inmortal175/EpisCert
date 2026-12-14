"""Resultado de verificar una firma PAdES de la orden (RF-26). Dominio puro, sin Django."""
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from apps.domain.signing.rules import SignatureProfile, SignerCertificateInfo


@dataclass(frozen=True)
class SignatureReport:
    """Lo que el verificador comprobó y extrajo de la firma nueva; la confianza es de T-272."""

    profile: SignatureProfile
    signer_dni: str | None
    signer_name: str
    signer_certificate_der: bytes
    certificate_fingerprint: str
    certificate_serial: str
    non_repudiation: bool
    not_before: datetime
    not_after: datetime
    chain_certificates_der: tuple[bytes, ...]
    timestamp_time: datetime | None


class OrderSignatureVerifier(Protocol):
    def verify(
        self, *, previous_pdf: bytes, signed_pdf: bytes, previous_signature_count: int
    ) -> SignatureReport: ...


class CertificateTrustChecker(Protocol):
    """Evalúa confianza y revocación del certificado de una firma ya verificada (RN-26.6)."""

    def check(self, report: SignatureReport, *, now: datetime) -> SignerCertificateInfo: ...
