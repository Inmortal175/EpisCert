from django.db import models

from .base import UUIDModel
from .certificate import Certificate


class EmailLog(UUIDModel):
    """Registro inmutable de un intento de envío (RNF-41, INV-10)."""

    STATUS_CHOICES = [
        ("sent", "Enviado"),
        ("error", "Error"),
        ("skipped", "Omitido"),
    ]

    certificate = models.ForeignKey(
        Certificate,
        on_delete=models.PROTECT,
        related_name="email_logs",
        null=True,
        blank=True,
    )
    email = models.EmailField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    reason = models.CharField(max_length=100, blank=True, default="")
    error = models.TextField(blank=True, default="")
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "email_log"
        verbose_name = "Registro de envío de email"
        verbose_name_plural = "Registros de envío de email"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.status}:{self.email}"
