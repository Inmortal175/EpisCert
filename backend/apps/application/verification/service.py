"""Verification application service (RF-11, RF-12).

Public verification by DNI and by opaque QR token. The service returns
whitelisted DTOs only and audits every attempt (RNF-25). No Django import:
repositories are injected or resolved from the registry (ADR-013).
"""
from datetime import UTC, datetime
from typing import Any

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError

from .dto import CertificateDocument, CertificateSummary, CertificateView


class VerificationService:
    """Resolve public certificate information without exposing PII."""

    def __init__(
        self,
        person_repository: Any | None = None,
        certificate_repository: Any | None = None,
        verification_token_repository: Any | None = None,
        audit_log_repository: Any | None = None,
    ) -> None:
        self._persons = person_repository or get_repository("person")
        self._certificates = certificate_repository or get_repository("certificate")
        self._tokens = verification_token_repository or get_repository(
            "verification_token"
        )
        self._audit = audit_log_repository or get_repository("audit_log")

    def by_dni(self, dni: str, ip: str = "") -> list[CertificateSummary]:
        """Return a whitelisted summary list; uniform empty list if unknown."""
        person = self._persons.find_by_dni(dni)
        if person is None:
            self._record("verify_by_dni", "Person", None, ip, "not_found")
            return []

        certificates = self._certificates.list_by_person_dni(dni)
        if not certificates:
            self._record("verify_by_dni", "Person", person.id, ip, "empty")
            return []

        summaries = [self._to_summary(certificate) for certificate in certificates]
        self._record(
            "verify_by_dni",
            "Person",
            person.id,
            ip,
            "ok",
            count=len(summaries),
        )
        return summaries

    def by_token(self, token: str, ip: str = "") -> CertificateView:
        """Resolve a QR token, registering the scan; raises 404/410 codes."""
        certificate = self._resolve_token(token, ip).certificate
        return self._to_view(certificate)

    def document_by_token(self, token: str, ip: str = "") -> CertificateDocument:
        """Resolve a QR token to the data needed to serve its PDF (RF-15).

        Shares token validation/audit/scan-count with `by_token`; the result is
        internal and never serialized to the public JSON API.
        """
        certificate = self._resolve_token(token, ip).certificate
        revocation = getattr(certificate, "revocation", None)
        return CertificateDocument(
            certificate_id=certificate.id,
            pdf_uri=certificate.pdf_uri,
            status="revoked" if revocation is not None else "issued",
        )

    def _resolve_token(self, token: str, ip: str = "") -> Any:
        verification_token = self._tokens.find_by_token(token)
        if verification_token is None:
            self._record(
                "verify_by_qr", "VerificationToken", None, ip, "not_found"
            )
            raise DomainError("token_not_found")

        if self._is_expired(verification_token):
            self._record(
                "verify_by_qr",
                "VerificationToken",
                verification_token.id,
                ip,
                "expired",
            )
            raise DomainError("token_expired")

        self._tokens.increment_scan_count(verification_token.id)
        self._record(
            "verify_by_qr", "VerificationToken", verification_token.id, ip, "ok"
        )
        return verification_token

    def _record(
        self,
        action: str,
        entity_type: str,
        entity_id: Any,
        ip: str,
        result: str,
        **extra: Any,
    ) -> None:
        metadata = {"ip": ip, "result": result}
        metadata.update(extra)
        self._audit.create(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            metadata=metadata,
        )

    @staticmethod
    def _is_expired(verification_token: Any) -> bool:
        expires_at = verification_token.expires_at
        return expires_at is not None and expires_at < datetime.now(UTC)

    @staticmethod
    def _to_summary(certificate: Any) -> CertificateSummary:
        snapshot = getattr(certificate, "data_snapshot", None) or {}
        system_fields = snapshot.get("system_fields") or {}
        return CertificateSummary(
            certificate_type_name=VerificationService._type_name(certificate),
            certificate_code=system_fields.get("certificate_code", ""),
            issued_at=certificate.issued_at,
            status="revoked" if certificate.is_revoked else "issued",
            token=certificate.verification_token.token,
        )

    @staticmethod
    def _to_view(certificate: Any) -> CertificateView:
        revocation = getattr(certificate, "revocation", None)
        return CertificateView(
            certificate_type_name=VerificationService._type_name(certificate),
            issued_at=certificate.issued_at,
            status="revoked" if revocation is not None else "issued",
            revoked_at=revocation.revoked_at if revocation is not None else None,
            revocation_reason=revocation.reason if revocation is not None else None,
        )

    @staticmethod
    def _type_name(certificate: Any) -> str:
        return certificate.template_version.template.certificate_type.name
