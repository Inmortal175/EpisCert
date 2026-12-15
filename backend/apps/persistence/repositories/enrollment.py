from apps.persistence.locks import lock_row
from apps.persistence.models import Enrollment


class DjangoEnrollmentRepository:
    """Enrollment repository backed by the Django ORM."""

    def get(self, enrollment_id):
        return (
            Enrollment.objects.select_related("certificate_type")
            .filter(id=enrollment_id)
            .first()
        )

    def get_for_update(self, enrollment_id):
        lock_row(Enrollment, enrollment_id)
        return (
            Enrollment.objects.select_for_update()
            .select_related("certificate_type")
            .filter(id=enrollment_id)
            .first()
        )

    def create(self, *, certificate_type_id, name, issue_date=None) -> Enrollment:
        return Enrollment.objects.create(
            certificate_type_id=certificate_type_id, name=name, issue_date=issue_date
        )

    def set_status(self, enrollment, status: str) -> None:
        enrollment.status = status
        enrollment.save(update_fields=["status"])

    def list(self) -> list[Enrollment]:
        return list(
            Enrollment.objects.select_related("certificate_type").order_by("-created_at")
        )

    def update(self, enrollment, *, name=None, issue_date=None) -> Enrollment:
        if name is not None:
            enrollment.name = name
        if issue_date is not None:
            enrollment.issue_date = issue_date
        enrollment.save()
        return enrollment
