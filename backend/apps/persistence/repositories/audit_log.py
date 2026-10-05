from apps.persistence.models import AuditLog


class DjangoAuditLogRepository:
    """AuditLog repository backed by the Django ORM."""

    def create(
        self,
        *,
        action: str,
        entity_type: str,
        entity_id=None,
        metadata: dict | None = None,
        actor: str = "",
    ) -> AuditLog:
        return AuditLog.objects.create(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            metadata=metadata or {},
            actor=actor,
        )
