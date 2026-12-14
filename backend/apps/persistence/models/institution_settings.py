"""Identidad institucional singleton (RF-25, ADR-025). Patrón de EmailSettings."""
from django.db import models

from .base import TimeStampedModel


class InstitutionSettings(TimeStampedModel):
    id = models.SmallIntegerField(primary_key=True, default=1)
    entity_name = models.CharField(max_length=150, blank=True, default="")
    pdf_author = models.CharField(max_length=120, blank=True, default="")
    certificate_email_subject = models.CharField(
        max_length=150, default="Tu certificado está disponible"
    )
    certificate_email_body = models.TextField(
        default="Puede verificar la autenticidad de su certificado en el siguiente enlace.\n{verification_url}",
    )
    contact_email = models.CharField(max_length=254, blank=True, default="")
    contact_phone = models.CharField(max_length=30, blank=True, default="")
    website = models.CharField(max_length=200, blank=True, default="")
    address = models.CharField(max_length=200, blank=True, default="")
    # RF-26, RN-26.1: si es true, emitir exige una orden de emisión autorizada.
    signed_order_required = models.BooleanField(default=False)

    class Meta:
        db_table = "institution_settings"
        verbose_name = "Identidad institucional"
        verbose_name_plural = "Identidad institucional"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(id=1),
                name="ck_institution_settings_singleton",
            ),
        ]
