from django.db import models

from .base import UUIDModel


class AuditLog(UUIDModel):
    """Registro inmutable de acciones relevantes (RF-14)."""

    entity_type = models.CharField(max_length=50)
    entity_id = models.UUIDField(null=True, blank=True)
    action = models.CharField(max_length=50)
    metadata = models.JSONField(default=dict, blank=True)
    actor = models.CharField(max_length=100, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "audit_log"
        verbose_name = "Auditoría"
        verbose_name_plural = "Auditoría"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.action}({self.entity_type})"
