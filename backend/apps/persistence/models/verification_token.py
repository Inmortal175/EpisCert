from django.db import models

from .base import UUIDModel
from .certificate import Certificate


class VerificationToken(UUIDModel):
    """Token opaco 1:1 con un Certificate, codificado en el QR (INV-07)."""

    certificate = models.OneToOneField(
        Certificate,
        on_delete=models.CASCADE,
        related_name="verification_token",
    )
    token = models.CharField(max_length=64, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    scan_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "verification_token"
        verbose_name = "Token de verificación"
        verbose_name_plural = "Tokens de verificación"

    def __str__(self) -> str:
        return f"token({self.certificate_id})"
