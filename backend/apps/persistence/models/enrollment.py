from django.db import models

from .base import TimeStampedModel, UUIDModel
from .certificate_type import CertificateType
from .enums import EnrollmentStatus


class Enrollment(UUIDModel, TimeStampedModel):
    """Promoción: agrupa personas que recibirán un CertificateType (RF-03)."""

    certificate_type = models.ForeignKey(
        CertificateType,
        on_delete=models.PROTECT,
        related_name="enrollments",
    )
    name = models.CharField(max_length=255)
    issue_date = models.DateField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=EnrollmentStatus.choices,
        default=EnrollmentStatus.DRAFT,
    )

    class Meta:
        db_table = "enrollment"
        verbose_name = "Promoción"
        verbose_name_plural = "Promociones"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name
