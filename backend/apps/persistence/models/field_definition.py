from django.db import models

from .base import UUIDModel
from .certificate_type import CertificateType
from .enums import FieldDataType, FieldSource


class FieldDefinition(UUIDModel):
    """Declaración de un campo que aparece en un CertificateType (RF-02)."""

    certificate_type = models.ForeignKey(
        CertificateType,
        on_delete=models.CASCADE,
        related_name="field_definitions",
    )
    key = models.CharField(max_length=50)
    label = models.CharField(max_length=100)
    source = models.CharField(max_length=20, choices=FieldSource.choices)
    source_path = models.CharField(max_length=255, blank=True, default="")
    data_type = models.CharField(max_length=20, choices=FieldDataType.choices)
    required = models.BooleanField(default=False)

    class Meta:
        db_table = "field_definition"
        verbose_name = "Definición de campo"
        verbose_name_plural = "Definiciones de campo"
        ordering = ["certificate_type_id", "key"]
        constraints = [
            models.UniqueConstraint(
                fields=["certificate_type", "key"],
                name="uq_field_definition_type_key",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.certificate_type_id}:{self.key}"
