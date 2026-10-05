from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class EnrollmentBatchRepository(Protocol):
    def get_by_file_sha256(self, file_sha256: str) -> Any | None:
        """Return the EnrollmentBatch for a file hash, or None (idempotency)."""
        ...

    def create(self, *, file_uri: str, file_sha256: str, total_rows: int) -> Any:
        """Persist and return a new EnrollmentBatch."""
        ...

    def update_counters(self, batch: Any, *, ok_rows: int, error_rows: int) -> None:
        """Update the batch row counters."""
        ...
