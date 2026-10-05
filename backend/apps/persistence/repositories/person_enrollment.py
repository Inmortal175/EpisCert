from apps.persistence.models import PersonEnrollment
from apps.persistence.models.enums import PersonEnrollmentStatus


class DjangoPersonEnrollmentRepository:
    """PersonEnrollment repository backed by the Django ORM."""

    def mark_issued(self, person_enrollment: PersonEnrollment) -> None:
        person_enrollment.status = PersonEnrollmentStatus.ISSUED
        person_enrollment.save(update_fields=["status"])
