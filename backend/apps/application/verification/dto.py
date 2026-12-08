"""Read-only DTOs for public verification (RF-11, RF-12).

Strict whitelists: these DTOs are the ONLY shape the public API may
serialize. They deliberately omit PII (`dni`, `full_name`, `email`,
`row_data`, `data_snapshot`) as required by RN-20.5 / RNF-06.
"""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class CertificateSummary:
    """Item returned by verification by DNI."""

    certificate_type_name: str
    certificate_code: str
    issued_at: datetime
    status: str
    token: str


@dataclass(frozen=True)
class CertificateView:
    """Detail returned by verification by QR token."""

    certificate_type_name: str
    issued_at: datetime
    status: str
    revoked_at: datetime | None
    revocation_reason: str | None


@dataclass(frozen=True)
class CertificateDocument:
    """Internal reference used to serve the PDF (never serialized publicly)."""

    certificate_id: object
    pdf_uri: str
    status: str
    pdf_sha256: str = ""
