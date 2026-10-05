from django.db import models

from .base import UUIDModel


class EnrollmentBatch(UUIDModel):
    """Carga concreta de Excel, con trazabilidad e idempotencia por hash."""

    file_uri = models.CharField(max_length=500)
    file_sha256 = models.CharField(max_length=64, db_index=True)
    total_rows = models.PositiveIntegerField(default=0)
    ok_rows = models.PositiveIntegerField(default=0)
    error_rows = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "enrollment_batch"
        verbose_name = "Lote de carga"
        verbose_name_plural = "Lotes de carga"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"batch {self.id} ({self.total_rows} rows)"
