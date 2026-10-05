from django.db import models

from .base import UUIDModel
from .enums import AssetKind


class Asset(UUIDModel):
    """Archivo de imagen (firma, sello, logo) con su hash SHA-256."""

    kind = models.CharField(max_length=20, choices=AssetKind.choices)
    uri = models.CharField(max_length=500)
    sha256 = models.CharField(max_length=64)
    mime = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "asset"
        verbose_name = "Recurso"
        verbose_name_plural = "Recursos"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.kind}:{self.id}"
