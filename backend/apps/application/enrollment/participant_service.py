"""Add a single participant to an Enrollment (RF-03, US-01).

Complements the bulk Excel ingestion with an individual, validated insert.
Application layer: no Django imports (ADR-013); persistence goes through
repository ports resolved from the registry.
"""
import re
from typing import Any

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError

DNI_PATTERN = re.compile(r"^[0-9]{6,15}$")


class ParticipantService:
    """Create a PersonEnrollment from a single participant's field values."""

    def __init__(
        self,
        enrollment_repository: Any | None = None,
        field_definition_repository: Any | None = None,
        person_enrollment_repository: Any | None = None,
        person_resolver: Any | None = None,
        audit_log_repository: Any | None = None,
        unit_of_work: Any | None = None,
        person_repository: Any | None = None,
    ) -> None:
        self._enrollments = enrollment_repository or get_repository("enrollment")
        self._fields = field_definition_repository or get_repository(
            "field_definition"
        )
        self._person_enrollments = person_enrollment_repository or get_repository(
            "person_enrollment"
        )
        if person_resolver is not None:
            self._persons = person_resolver
        else:
            from apps.application.excel_ingestion.resolver import PersonResolver

            self._persons = PersonResolver()
        self._person_repo = person_repository or get_repository("person")
        self._audit = audit_log_repository or get_repository("audit_log")
        self._uow = unit_of_work or get_repository("unit_of_work")

    def add(self, enrollment_id: Any, values: dict) -> Any:
        with self._uow.atomic():
            enrollment = self._enrollments.get_for_update(enrollment_id)
            if enrollment is None:
                raise DomainError("not_found")
            if enrollment.status in ("issuing", "archived"):
                raise DomainError("enrollment_not_editable")

            definitions = self._fields.list_for_certificate_type(
                enrollment.certificate_type_id
            )
            dni_key = self._field_key(definitions, "dni", "dni")
            name_key = self._field_key(definitions, "full_name", "full_name")
            email_key = self._field_key(definitions, "email", "email")

            raw_dni = values.get(dni_key)
            if raw_dni is None or str(raw_dni).strip() == "":
                raise DomainError("dni_ausente")
            dni = str(raw_dni).strip()
            if not DNI_PATTERN.match(dni):
                raise DomainError("invalid_dni")

            missing = self._first_missing_required(definitions, values)
            if missing is not None:
                raise DomainError("required_field_missing")

            person, previous_email = self._persons.resolve(
                dni=dni,
                full_name=str(values.get(name_key) or "").strip(),
                email=str(values.get(email_key) or "").strip(),
            )
            if previous_email is not None:
                self._audit.create(
                    action="person_email_updated",
                    entity_type="Person",
                    entity_id=person.id,
                    metadata={"previous": previous_email, "new": person.email},
                )
            if self._person_enrollments.exists(enrollment.id, person.id):
                raise DomainError("duplicate_participant")

            source_row = self._person_enrollments.next_source_row(enrollment.id)
            person_enrollment = self._person_enrollments.create(
                enrollment=enrollment,
                person=person,
                batch=None,
                source_row=source_row,
                row_data=dict(values),
                status="pending",
            )
            self._audit.create(
                action="participant_added",
                entity_type="PersonEnrollment",
                entity_id=person_enrollment.id,
                metadata={"enrollment_id": str(enrollment.id)},
            )
            return person_enrollment

    def update_person(
        self,
        person_id: Any,
        *,
        full_name: str | None = None,
        dni: str | None = None,
        email: str | None = None,
    ) -> Any:
        """Correct a Person's data (global). Affects future issuances only."""
        with self._uow.atomic():
            person = self._person_repo.get(person_id)
            if person is None:
                raise DomainError("not_found")
            if dni is not None and dni != person.dni:
                if not DNI_PATTERN.match(dni):
                    raise DomainError("invalid_dni")
                if self._person_repo.exists_with_dni(dni, exclude_id=person.id):
                    raise DomainError("dni_already_exists")
            updated = self._person_repo.update(
                person, full_name=full_name, dni=dni, email=email
            )
            self._audit.create(
                action="person_updated",
                entity_type="Person",
                entity_id=updated.id,
                metadata={},
            )
            return updated

    def update_row_data(
        self, enrollment_id: Any, person_enrollment_id: Any, row_data: dict
    ) -> Any:
        """Correct the enrollment-specific values of a participant."""
        with self._uow.atomic():
            person_enrollment = self._person_enrollments.get(
                enrollment_id, person_enrollment_id
            )
            if person_enrollment is None:
                raise DomainError("not_found")
            if person_enrollment.status in ("issued", "skipped"):
                raise DomainError("participant_locked")
            self._person_enrollments.set_row_data(person_enrollment, row_data)
            self._audit.create(
                action="participant_updated",
                entity_type="PersonEnrollment",
                entity_id=person_enrollment.id,
                metadata={"enrollment_id": str(enrollment_id)},
            )
            return person_enrollment

    def retry(self, enrollment_id: Any, person_enrollment_id: Any) -> Any:
        """Revert a failed PersonEnrollment to pending so it can be re-issued (RF-16)."""
        with self._uow.atomic():
            person_enrollment = self._person_enrollments.get(
                enrollment_id, person_enrollment_id
            )
            if person_enrollment is None:
                raise DomainError("not_found")
            if person_enrollment.status != "error":
                raise DomainError("participant_not_error")
            self._person_enrollments.mark_pending(person_enrollment)
            self._audit.create(
                action="issuance_retry",
                entity_type="PersonEnrollment",
                entity_id=person_enrollment.id,
                metadata={"enrollment_id": str(enrollment_id)},
            )
            return person_enrollment

    @staticmethod
    def _field_key(definitions: list, source_path: str, default: str) -> str:
        for definition in definitions:
            if (
                definition.source == "person"
                and definition.source_path == source_path
            ):
                return definition.key
        return default

    @staticmethod
    def _first_missing_required(definitions: list, values: dict) -> str | None:
        for definition in definitions:
            if not definition.required:
                continue
            value = values.get(definition.key)
            if value is None or str(value).strip() == "":
                return definition.key
        return None
