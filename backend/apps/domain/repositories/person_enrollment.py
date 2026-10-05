from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class PersonEnrollmentRepository(Protocol):
    def mark_issued(self, person_enrollment: Any) -> None:
        """Set the PersonEnrollment status to issued."""
        ...
