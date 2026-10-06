from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class PersonRepository(Protocol):
    def upsert_by_dni(
        self, *, dni: str, full_name: str, email: str | None = None
    ) -> Any:
        """Return the Person for `dni`, creating it if missing (INV-05)."""
        ...

    def find_by_dni(self, dni: str) -> Any | None:
        """Return the Person for `dni`, or None (RF-11)."""
        ...
