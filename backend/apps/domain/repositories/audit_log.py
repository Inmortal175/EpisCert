from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AuditLogRepository(Protocol):
    def create(
        self,
        *,
        action: str,
        entity_type: str,
        entity_id: Any = None,
        metadata: dict | None = None,
        actor: str = "",
    ) -> Any:
        """Persist and return an AuditLog entry (RF-14)."""
        ...
