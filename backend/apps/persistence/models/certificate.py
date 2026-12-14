from django.db import models

from .base import UUIDModel
from .issuance_order import IssuanceOrder
from .person_enrollment import PersonEnrollment
from .template_version import TemplateVersion


class Certificate(UUIDModel):
    """PDF emitido con snapshot congelado y hash verificable (INV-06, INV-08).

    El estado (`issued`/`revoked`) es derivado: se calcula por la existencia
    de un `CertificateRevocation`. No se almacena como columna.
    """

    person_enrollment = models.OneToOneField(
        PersonEnrollment,
        on_delete=models.PROTECT,
        related_name="certificate",
    )
    template_version = models.ForeignKey(
        TemplateVersion,
        on_delete=models.PROTECT,
        related_name="certificates",
    )
    data_snapshot = models.JSONField()
    pdf_uri = models.CharField(max_length=500)
    pdf_sha256 = models.CharField(max_length=64)
    issued_at = models.DateTimeField()
    expires_at = models.DateTimeField(null=True, blank=True)
    # RF-26: pertenencia al lote firmado. Los tres van juntos o ninguno (ck_certificate_order).
    order = models.ForeignKey(
        IssuanceOrder,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="certificates",
    )
    order_leaf_index = models.PositiveIntegerField(null=True, blank=True)
    order_proof = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "certificate"
        verbose_name = "Certificado"
        verbose_name_plural = "Certificados"
        ordering = ["-issued_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    order__isnull=True, order_leaf_index__isnull=True, order_proof__isnull=True
                )
                | models.Q(
                    order__isnull=False, order_leaf_index__isnull=False, order_proof__isnull=False
                ),
                name="ck_certificate_order",
            ),
        ]

    def __str__(self) -> str:
        return f"certificate {self.id}"

    @property
    def is_revoked(self) -> bool:
        return hasattr(self, "revocation")
