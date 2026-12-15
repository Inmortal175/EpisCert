"""Person resolution by DNI (INV-05)."""
from typing import Any

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError


class PersonResolver:
    """Resolve a Person by DNI, reusing the existing row when present."""

    def __init__(self, person_repository: Any | None = None) -> None:
        self._persons = person_repository or get_repository("person")

    def resolve(
        self, *, dni: str, full_name: str, email: str | None = None, known: dict | None = None
    ) -> tuple[Any, str | None]:
        if not dni:
            raise DomainError("invalid_dni")
        return self._persons.upsert_by_dni(
            dni=dni, full_name=full_name, email=email, known=known
        )

    def known(self, dnis) -> dict:
        """Personas ya registradas, para leerlas todas antes de escribir."""
        return self._persons.find_by_dnis(dnis)
