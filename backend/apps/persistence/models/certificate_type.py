from django.db import models

from .base import TimeStampedModel, UUIDModel


class CertificateType(UUIDModel, TimeStampedModel):
    """Categoría lógica de certificado (RF-01)."""

    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    active = models.BooleanField(default=True)
    active_version = models.ForeignKey(
        "TemplateVersion",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="active_for_types",
    )

    class Meta:
        db_table = "certificate_type"
        verbose_name = "Tipo de certificado"
        verbose_name_plural = "Tipos de certificado"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"
