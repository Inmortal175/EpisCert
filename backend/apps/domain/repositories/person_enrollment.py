from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class PersonEnrollmentRepository(Protocol):
    def mark_issued(self, person_enrollment: Any) -> None:
        """Set the PersonEnrollment status to issued."""
        ...

    def exists(self, enrollment_id: Any, person_id: Any) -> bool:
        """Return True if (enrollment, person) already has a PersonEnrollment (INV-04)."""
        ...

    def create(
        self,
        *,
        enrollment: Any,
        person: Any,
        batch: Any,
        source_row: int,
        row_data: dict,
        status: str,
        error_message: str = "",
    ) -> Any:
        """Persist and return a new PersonEnrollment (person may be None)."""
        ...

    def count_by_status(self, batch_id: Any, status: str) -> int:
        """Return the number of PersonEnrollments of a batch in the given status."""
        ...
