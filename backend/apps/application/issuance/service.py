"""Issuance service (INV-06, RF-09).

Minimal for iteration 2: creates the Certificate, the VerificationToken
and marks the PersonEnrollment as issued. Rendering and QR image
injection arrive in iteration 5 (ADR-008 phase 1 is synchronous).
No Django imports: persistence is reached through repository ports.
"""
from datetime import UTC, date, datetime
from typing import Any

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError
from apps.domain.qr.token import generate_token

from .snapshot import SnapshotBuilder


class IssuanceService:
    """Issue a certificate for a PersonEnrollment (idempotent, INV-06)."""

    def __init__(
        self,
        certificate_repository: Any | None = None,
        token_repository: Any | None = None,
        person_enrollment_repository: Any | None = None,
        unit_of_work: Any | None = None,
        snapshot_builder: SnapshotBuilder | None = None,
        token_generator: Any | None = None,
    ) -> None:
        self._certificates = certificate_repository or get_repository("certificate")
        self._tokens = token_repository or get_repository("verification_token")
        self._person_enrollments = person_enrollment_repository or get_repository(
            "person_enrollment"
        )
        self._uow = unit_of_work or get_repository("unit_of_work")
        self._snapshot_builder = snapshot_builder or SnapshotBuilder()
        self._token_generator = token_generator or generate_token

    def issue(self, person_enrollment: Any, template_version: Any) -> Any:
        with self._uow.atomic():
            return self._issue(person_enrollment, template_version)

    def _issue(self, person_enrollment: Any, template_version: Any) -> Any:
        enrollment = person_enrollment.enrollment
        if enrollment.status != "issuing":
            raise DomainError("enrollment_not_issuing")
        if template_version.published_at is None:
            raise DomainError("template_not_published")

        existing = self._certificates.get_by_person_enrollment(person_enrollment.id)
        if existing is not None:
            return existing

        certificate = self._certificates.create(
            person_enrollment=person_enrollment,
            template_version=template_version,
            data_snapshot=self._build_snapshot(person_enrollment, template_version),
            pdf_uri=f"pending://certificate/{person_enrollment.id}",
            pdf_sha256="0" * 64,
            issued_at=datetime.now(UTC),
        )
        self._tokens.create(certificate=certificate, token=self._token_generator())
        self._person_enrollments.mark_issued(person_enrollment)
        # TODO(iter-5): AuditLog(action="certificate_issued") via audit repository.
        return certificate

    def _build_snapshot(self, person_enrollment: Any, template_version: Any) -> dict:
        person = person_enrollment.person
        row_data = person_enrollment.row_data or {}
        field_keys = sorted(row_data.keys()) or ["certificate_code"]
        system_fields = {
            "issue_date": self._issue_date(person_enrollment).isoformat(),
            "certificate_code": self._certificate_code(person_enrollment),
        }
        return self._snapshot_builder.build(
            person_data={
                "dni": person.dni,
                "full_name": person.full_name,
                "email": person.email,
            },
            row_data=row_data,
            system_fields=system_fields,
            template_version_id=template_version.id,
            field_keys=field_keys,
        )

    @staticmethod
    def _issue_date(person_enrollment: Any) -> date:
        return person_enrollment.enrollment.issue_date or date.today()

    @staticmethod
    def _certificate_code(person_enrollment: Any) -> str:
        code = person_enrollment.enrollment.certificate_type.code
        year = (person_enrollment.enrollment.issue_date or date.today()).year
        return f"{code}-{year}-{str(person_enrollment.id)[:8]}"
