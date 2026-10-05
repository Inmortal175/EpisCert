from django.db import models

from .base import TimeStampedModel, UUIDModel
from .certificate_type import CertificateType


class Template(UUIDModel, TimeStampedModel):
    """Agrupador lógico de versiones de una plantilla (US-02)."""

    certificate_type = models.ForeignKey(
        CertificateType,
        on_delete=models.CASCADE,
        related_name="templates",
    )
    name = models.CharField(max_length=255)
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "template"
        verbose_name = "Plantilla"
        verbose_name_plural = "Plantillas"
        ordering = ["certificate_type_id", "name"]

    def __str__(self) -> str:
        return self.name
