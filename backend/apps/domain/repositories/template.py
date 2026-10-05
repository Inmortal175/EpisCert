from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class TemplateRepository(Protocol):
    def get(self, template_id: Any) -> Any | None:
        """Return the Template by id, or None."""
        ...

    def create(self, *, certificate_type_id: Any, name: str, active: bool = True) -> Any:
        """Persist and return a new Template."""
        ...

    def list(self) -> list[Any]:
        """Return all Templates (with certificate_type loaded)."""
        ...
