from django.db.models import Max

from apps.persistence.locks import lock_row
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

    def participant_person_ids(self, enrollment_id) -> set:
        return set(
            PersonEnrollment.objects.filter(enrollment_id=enrollment_id)
            .exclude(status=PersonEnrollmentStatus.SKIPPED)
            .exclude(person_id=None)
            .values_list("person_id", flat=True)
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

    def next_source_row(self, enrollment_id) -> int:
        current = PersonEnrollment.objects.filter(
            enrollment_id=enrollment_id
        ).aggregate(max_row=Max("source_row"))["max_row"]
        return (current or 0) + 1

    def list_pending(self, enrollment_id) -> list[PersonEnrollment]:
        return list(
            PersonEnrollment.objects.filter(
                enrollment_id=enrollment_id,
                status=PersonEnrollmentStatus.PENDING,
            )
            .select_related("person", "enrollment__certificate_type")
            .order_by("source_row")
        )

    def get(self, enrollment_id, person_enrollment_id) -> PersonEnrollment | None:
        return (
            PersonEnrollment.objects.filter(
                id=person_enrollment_id, enrollment_id=enrollment_id
            )
            .select_related("person", "enrollment__certificate_type")
            .first()
        )

    def get_for_update(self, person_enrollment_id) -> PersonEnrollment | None:
        lock_row(PersonEnrollment, person_enrollment_id)
        return (
            PersonEnrollment.objects.select_for_update(of=("self",))
            .select_related("person", "enrollment__certificate_type")
            .filter(id=person_enrollment_id)
            .first()
        )

    def mark_pending(self, person_enrollment: PersonEnrollment) -> None:
        person_enrollment.status = PersonEnrollmentStatus.PENDING
        person_enrollment.error_message = ""
        person_enrollment.save(update_fields=["status", "error_message"])

    def set_row_data(self, person_enrollment: PersonEnrollment, row_data: dict) -> None:
        person_enrollment.row_data = row_data
        person_enrollment.save(update_fields=["row_data"])
