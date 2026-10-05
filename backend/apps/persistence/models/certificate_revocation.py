from django.db import models

from .base import UUIDModel
from .certificate import Certificate


class CertificateRevocation(UUIDModel):
    """Registro de revocación; su existencia define el estado `revoked`."""

    certificate = models.OneToOneField(
        Certificate,
        on_delete=models.CASCADE,
        related_name="revocation",
    )
    reason = models.TextField()
    revoked_at = models.DateTimeField()
    revoked_by = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        db_table = "certificate_revocation"
        verbose_name = "Revocación de certificado"
        verbose_name_plural = "Revocaciones de certificado"

    def __str__(self) -> str:
        return f"revocation({self.certificate_id})"
