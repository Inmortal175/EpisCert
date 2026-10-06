from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class VerificationTokenRepository(Protocol):
    def create(self, *, certificate: Any, token: str) -> Any:
        """Persist and return a new VerificationToken (INV-07)."""
        ...

    def find_by_token(self, token: str) -> Any | None:
        """Return the VerificationToken for `token`, or None (RF-12)."""
        ...

    def increment_scan_count(self, token_id: Any) -> None:
        """Atomically increment `scan_count` (RF-12, RN-12.3)."""
        ...
