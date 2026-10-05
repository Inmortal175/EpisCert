from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class PersonEnrollmentRepository(Protocol):
    def mark_issued(self, person_enrollment: Any) -> None:
        """Set the PersonEnrollment status to issued."""
        ...

    def mark_error(self, person_enrollment: Any, message: str) -> None:
        """Set the PersonEnrollment status to error with a message (RN-09.6)."""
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

    def count_for_enrollment(self, enrollment_id: Any, status: str) -> int:
        """Return the number of PersonEnrollments of an Enrollment in a status."""
        ...

    def list_pending(self, enrollment_id: Any) -> list[Any]:
        """Return the pending PersonEnrollments of an Enrollment."""
        ...
