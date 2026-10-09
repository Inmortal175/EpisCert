"""Enrollment application service (RF-03, RF-05)."""
from typing import Any

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError


class EnrollmentService:
    """Manage Enrollment lifecycle transitions."""

    def __init__(
        self,
        enrollment_repository: Any | None = None,
        person_enrollment_repository: Any | None = None,
        template_version_repository: Any | None = None,
        audit_log_repository: Any | None = None,
        unit_of_work: Any | None = None,
    ) -> None:
        self._enrollments = enrollment_repository or get_repository("enrollment")
        self._person_enrollments = person_enrollment_repository or get_repository(
            "person_enrollment"
        )
        self._template_versions = template_version_repository or get_repository(
            "template_version"
        )
        self._audit = audit_log_repository or get_repository("audit_log")
        self._uow = unit_of_work or get_repository("unit_of_work")

    def update(
        self,
        enrollment_id: Any,
        *,
        name: str | None = None,
        issue_date: Any = None,
    ) -> Any:
        with self._uow.atomic():
            enrollment = self._enrollments.get_for_update(enrollment_id)
            if enrollment is None:
                raise DomainError("not_found")
            if issue_date is not None and enrollment.status not in ("draft", "ready"):
                raise DomainError("enrollment_locked")
            self._enrollments.update(enrollment, name=name, issue_date=issue_date)
            self._audit.create(
                action="enrollment_updated",
                entity_type="Enrollment",
                entity_id=enrollment.id,
                metadata={},
            )
            return enrollment

    def mark_ready(self, enrollment_id: Any) -> Any:
        with self._uow.atomic():
            enrollment = self._enrollments.get_for_update(enrollment_id)
            if enrollment is None:
                raise DomainError("not_found")
            if not self._template_versions.exists_published_for_certificate_type(
                enrollment.certificate_type_id
            ):
                raise DomainError("enrollment_has_no_published_template")
            pending = self._person_enrollments.count_for_enrollment(
                enrollment_id, "pending"
            )
            if pending < 1:
                raise DomainError("enrollment_has_no_pending_person_enrollments")

            self._enrollments.set_status(enrollment, "ready")
            self._audit.create(
                action="enrollment_marked_ready",
                entity_type="Enrollment",
                entity_id=enrollment.id,
                metadata={"pending": pending},
            )
            return enrollment
