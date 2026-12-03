from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class PersonRepository(Protocol):
    def upsert_by_dni(
        self, *, dni: str, full_name: str, email: str | None = None
    ) -> tuple[Any, str | None]:
        """Return (Person, previous_email) for `dni`, creating it if missing (INV-05).

        `previous_email` is set only when a non-empty email replaced a different one.
        """
        ...

    def find_by_dni(self, dni: str) -> Any | None:
        """Return the Person for `dni`, or None (RF-11)."""
        ...

    def get(self, person_id: Any) -> Any | None:
        """Return a Person by id, or None."""
        ...

    def exists_with_dni(self, dni: str, exclude_id: Any = None) -> bool:
        """Return True if another Person (≠ exclude_id) already uses `dni` (INV-05)."""
        ...

    def update(
        self, person: Any, *, full_name=None, dni=None, email=None
    ) -> Any:
        """Update the given Person's editable fields and return it."""
        ...
