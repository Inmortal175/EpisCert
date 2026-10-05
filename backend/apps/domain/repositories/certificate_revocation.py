from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class CertificateRevocationRepository(Protocol):
    def exists_for_certificate(self, certificate_id: Any) -> bool:
        """Return True if the Certificate already has a revocation."""
        ...

    def create(
        self,
        *,
        certificate: Any,
        reason: str,
        revoked_at: Any,
        revoked_by: str = "",
    ) -> Any:
        """Persist and return a new CertificateRevocation."""
        ...
