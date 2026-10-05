from django.db import models

from .base import UUIDModel
from .enrollment import Enrollment
from .enrollment_batch import EnrollmentBatch
from .enums import PersonEnrollmentStatus
from .person import Person


class PersonEnrollment(UUIDModel):
    """Inscripción de una Person en un Enrollment: unidad de trabajo (INV-04)."""

    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name="person_enrollments",
    )
    person = models.ForeignKey(
        Person,
        on_delete=models.PROTECT,
        related_name="person_enrollments",
        null=True,
        blank=True,
    )
    batch = models.ForeignKey(
        EnrollmentBatch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="person_enrollments",
    )
    source_row = models.PositiveIntegerField()
    row_data = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=20,
        choices=PersonEnrollmentStatus.choices,
        default=PersonEnrollmentStatus.PENDING,
    )
    error_message = models.TextField(blank=True, default="")

    class Meta:
        db_table = "person_enrollment"
        verbose_name = "Inscripción de persona"
        verbose_name_plural = "Inscripciones de persona"
        ordering = ["enrollment_id", "source_row"]
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "person"],
                condition=~models.Q(status="skipped"),
                name="uniq_enrollment_person_not_skipped",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.enrollment_id}:{self.person_id}"
