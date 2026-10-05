"""Revocation application service (RF-13)."""
from datetime import UTC, datetime
from typing import Any

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError


class RevocationService:
    """Revoke a Certificate; the revocation row defines the derived state."""

    def __init__(
        self,
        certificate_repository: Any | None = None,
        revocation_repository: Any | None = None,
        audit_log_repository: Any | None = None,
        unit_of_work: Any | None = None,
    ) -> None:
        self._certificates = certificate_repository or get_repository("certificate")
        self._revocations = revocation_repository or get_repository(
            "certificate_revocation"
        )
        self._audit = audit_log_repository or get_repository("audit_log")
        self._uow = unit_of_work or get_repository("unit_of_work")

    def revoke(self, certificate_id: Any, reason: str, actor: str = "") -> Any:
        with self._uow.atomic():
            certificate = self._certificates.get(certificate_id)
            if certificate is None:
                raise DomainError("not_found")
            if self._revocations.exists_for_certificate(certificate_id):
                raise DomainError("already_revoked")

            revocation = self._revocations.create(
                certificate=certificate,
                reason=reason,
                revoked_at=datetime.now(UTC),
                revoked_by=actor,
            )
            self._audit.create(
                action="certificate_revoked",
                entity_type="Certificate",
                entity_id=certificate.id,
                metadata={"reason": reason},
            )
            return revocation
