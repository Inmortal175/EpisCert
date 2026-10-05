from apps.persistence.models import PersonEnrollment
from apps.persistence.models.enums import PersonEnrollmentStatus


class DjangoPersonEnrollmentRepository:
    """PersonEnrollment repository backed by the Django ORM."""

    def mark_issued(self, person_enrollment: PersonEnrollment) -> None:
        person_enrollment.status = PersonEnrollmentStatus.ISSUED
        person_enrollment.save(update_fields=["status"])

    def mark_error(self, person_enrollment: PersonEnrollment, message: str) -> None:
        person_enrollment.status = PersonEnrollmentStatus.ERROR
        person_enrollment.error_message = message
        person_enrollment.save(update_fields=["status", "error_message"])

    def exists(self, enrollment_id, person_id) -> bool:
        if person_id is None:
            return False
        return (
            PersonEnrollment.objects.filter(
                enrollment_id=enrollment_id,
                person_id=person_id,
            )
            .exclude(status=PersonEnrollmentStatus.SKIPPED)
            .exists()
        )

    def create(
        self,
        *,
        enrollment,
        person,
        batch,
        source_row: int,
        row_data: dict,
        status: str,
        error_message: str = "",
    ) -> PersonEnrollment:
        return PersonEnrollment.objects.create(
            enrollment=enrollment,
            person=person,
            batch=batch,
            source_row=source_row,
            row_data=row_data,
            status=status,
            error_message=error_message,
        )

    def count_by_status(self, batch_id, status: str) -> int:
        return PersonEnrollment.objects.filter(
            batch_id=batch_id,
            status=status,
        ).count()

    def count_for_enrollment(self, enrollment_id, status: str) -> int:
        return PersonEnrollment.objects.filter(
            enrollment_id=enrollment_id,
            status=status,
        ).count()

    def list_pending(self, enrollment_id) -> list[PersonEnrollment]:
        return list(
            PersonEnrollment.objects.filter(
                enrollment_id=enrollment_id,
                status=PersonEnrollmentStatus.PENDING,
            )
            .select_related("person", "enrollment__certificate_type")
            .order_by("source_row")
        )
