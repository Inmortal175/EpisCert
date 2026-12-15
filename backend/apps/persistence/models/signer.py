from django.db import models

from ..constraints import CharsetLength
from .base import TimeStampedModel, UUIDModel


class Signer(UUIDModel, TimeStampedModel):
    """Persona autorizada a firmar órdenes de emisión con su DNIe (RF-26, INV-16).

    `certificate_fingerprint` (SHA-256 en hex minúscula) es opcional: si existe, solo ese
    certificado puede firmar por esta persona; vacío acepta cualquiera vigente y válido.
    Se desactiva en vez de borrarse para conservar el historial de firmas.
    """

    dni = models.CharField(max_length=8, unique=True)
    full_name = models.CharField(max_length=200)
    certificate_fingerprint = models.CharField(max_length=64, blank=True, default="")
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "signer"
        verbose_name = "Firmante"
        verbose_name_plural = "Firmantes"
        ordering = ["full_name"]
        constraints = [
            models.CheckConstraint(
                condition=CharsetLength("dni", chars="0-9", min_length=8),
                name="ck_signer_dni_format",
            ),
            models.CheckConstraint(
                condition=models.Q(certificate_fingerprint="")
                | models.Q(CharsetLength("certificate_fingerprint", chars="0-9a-f", min_length=64)),
                name="ck_signer_fingerprint_format",
            ),
        ]

    def __str__(self) -> str:
        return f"signer {self.dni}"
