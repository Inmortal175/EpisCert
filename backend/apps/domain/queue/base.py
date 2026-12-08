from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class IssuanceQueue(Protocol):
    """Port to hand a batch over to a background worker (RN-09.12, ADR-026)."""

    def enqueue(self, enrollment_id: Any) -> None:
        """Schedule `process_enrollment(enrollment_id)`; must be idempotent to run."""
        ...
