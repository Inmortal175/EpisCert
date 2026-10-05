from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class VerificationTokenRepository(Protocol):
    def create(self, *, certificate: Any, token: str) -> Any:
        """Persist and return a new VerificationToken (INV-07)."""
        ...
