from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class EnrollmentRepository(Protocol):
    def get(self, enrollment_id: Any) -> Any | None:
        """Return the Enrollment by id, or None."""
        ...

    def get_for_update(self, enrollment_id: Any) -> Any | None:
        """Return the Enrollment locked with SELECT ... FOR UPDATE, or None."""
        ...

    def create(self, *, certificate_type_id: Any, name: str, issue_date: Any = None) -> Any:
        """Persist and return a new Enrollment in draft status."""
        ...

    def set_status(self, enrollment: Any, status: str) -> None:
        """Update the Enrollment status."""
        ...

    def list(self) -> list[Any]:
        """Return all Enrollments (with certificate_type loaded)."""
        ...

    def update(self, enrollment: Any, *, name: str | None = None, issue_date: Any = None) -> Any:
        """Update the given Enrollment's editable fields and return it."""
        ...
