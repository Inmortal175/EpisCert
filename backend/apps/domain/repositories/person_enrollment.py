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

    def get(self, enrollment_id: Any, person_enrollment_id: Any) -> Any | None:
        """Return a PersonEnrollment scoped to an Enrollment, or None."""
        ...

    def get_for_update(self, person_enrollment_id: Any) -> Any | None:
        """Return the PersonEnrollment locked with SELECT ... FOR UPDATE, or None."""
        ...

    def mark_pending(self, person_enrollment: Any) -> None:
        """Revert a PersonEnrollment to pending and clear its error (RF-16)."""
        ...

    def set_row_data(self, person_enrollment: Any, row_data: dict) -> None:
        """Replace the PersonEnrollment row_data (enrollment-specific values)."""
        ...
