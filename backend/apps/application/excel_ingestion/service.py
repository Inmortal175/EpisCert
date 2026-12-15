"""Excel ingestion service (US-01, RF-04).

Parses an `.xlsx`, resolves people by DNI (INV-05), creates one
PersonEnrollment per row and isolates per-row errors. Idempotent by file
SHA-256 (RN-04.1). No Django imports: persistence goes through repository
ports resolved from the registry (ADR-013).
"""
import hashlib
import logging
import re
from typing import Any

from openpyxl.utils import column_index_from_string

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError

from .parser import is_valid_xlsx, read_rows
from .report import EmailChange, IngestionReport
from .resolver import PersonResolver
from .template import build_template

logger = logging.getLogger(__name__)

DNI_PATTERN = re.compile(r"^[0-9]{6,15}$")


class ExcelIngestionService:
    """Ingest an Excel of participants into an Enrollment (US-01)."""

    def __init__(
        self,
        enrollment_batch_repository: Any | None = None,
        field_definition_repository: Any | None = None,
        person_enrollment_repository: Any | None = None,
        person_resolver: PersonResolver | None = None,
        audit_log_repository: Any | None = None,
        unit_of_work: Any | None = None,
    ) -> None:
        self._batches = enrollment_batch_repository or get_repository("enrollment_batch")
        self._fields = field_definition_repository or get_repository("field_definition")
        self._person_enrollments = person_enrollment_repository or get_repository(
            "person_enrollment"
        )
        self._persons = person_resolver or PersonResolver()
        self._audit = audit_log_repository or get_repository("audit_log")
        self._uow = unit_of_work or get_repository("unit_of_work")

    def build_template(self, enrollment: Any) -> bytes:
        """Return an XLSX template with one column per field definition."""
        definitions = self._fields.list_for_certificate_type(
            enrollment.certificate_type_id
        )
        if not definitions:
            raise DomainError("certificate_type_has_no_fields")
        return build_template(definitions)

    def ingest(
        self, *, enrollment: Any, file_bytes: bytes, mapping: dict[str, str]
    ) -> IngestionReport:
        if enrollment.status in ("issuing", "archived"):
            raise DomainError("enrollment_not_editable")
        if not is_valid_xlsx(file_bytes):
            raise DomainError("invalid_file_format")

        sha256 = hashlib.sha256(file_bytes).hexdigest()
        rows = read_rows(file_bytes)

        with self._uow.atomic():
            existing = self._batches.get_by_file_sha256(sha256)
            if existing is not None:
                return self._report_from_existing(existing, sha256)
            return self._process(enrollment, rows, mapping, sha256)

    def _report_from_existing(self, batch: Any, sha256: str) -> IngestionReport:
        # skipped_rows is derived (skipped is terminal). Do NOT add a
        # column to EnrollmentBatch; see ADR-014 and 00-glossary.md.
        skipped_rows = self._person_enrollments.count_by_status(batch.id, "skipped")
        self._audit.create(
            action="excel_ingestion_skipped_duplicate",
            entity_type="enrollment_batch",
            entity_id=batch.id,
            metadata={"file_sha256": sha256},
        )
        return IngestionReport(
            batch_id=batch.id,
            total_rows=batch.total_rows,
            ok_rows=batch.ok_rows,
            error_rows=batch.error_rows,
            skipped_rows=skipped_rows,
        )

    def _process(
        self, enrollment: Any, rows: list[tuple], mapping: dict[str, str], sha256: str
    ) -> IngestionReport:
        # Se lee antes de escribir: en D1 las escrituras del bloque no se ven hasta confirmar.
        participants = self._person_enrollments.participant_person_ids(enrollment.id)
        batch = self._batches.create(
            file_uri=f"pending://upload/{sha256}",
            file_sha256=sha256,
            total_rows=len(rows),
        )
        definitions = self._fields.list_for_certificate_type(
            enrollment.certificate_type_id
        )
        required = [d for d in definitions if d.required]
        dni_key = self._field_key(definitions, "dni", default="dni")
        name_key = self._field_key(definitions, "full_name", default="full_name")
        email_key = self._field_key(definitions, "email", default="email")

        dnis = {
            str(self._extract_row_data(row, mapping).get(dni_key) or "").strip() for row in rows
        }
        known = self._persons.known(dnis - {""})

        ok_rows = error_rows = skipped_rows = 0
        email_changes: list[EmailChange] = []
        for source_row, row in enumerate(rows, start=1):
            try:
                status = self._process_row(
                    enrollment=enrollment,
                    batch=batch,
                    row=row,
                    source_row=source_row,
                    mapping=mapping,
                    dni_key=dni_key,
                    name_key=name_key,
                    email_key=email_key,
                    required=required,
                    email_changes=email_changes,
                    known=known,
                    participants=participants,
                )
            except Exception:  # noqa: BLE001 - isolate per-row failures (RN-04.4)
                logger.exception("excel row %s failed unexpectedly", source_row)
                self._create_row(
                    enrollment, None, batch, source_row, {}, "error", "unexpected_error"
                )
                status = "error"

            if status == "pending":
                ok_rows += 1
            elif status == "error":
                error_rows += 1
            else:
                skipped_rows += 1

        self._batches.update_counters(batch, ok_rows=ok_rows, error_rows=error_rows)
        self._audit.create(
            action="excel_ingested",
            entity_type="enrollment_batch",
            entity_id=batch.id,
            metadata={
                "total_rows": len(rows),
                "ok_rows": ok_rows,
                "error_rows": error_rows,
                "skipped_rows": skipped_rows,
            },
        )
        return IngestionReport(
            batch_id=batch.id,
            total_rows=len(rows),
            ok_rows=ok_rows,
            error_rows=error_rows,
            skipped_rows=skipped_rows,
            email_changes=tuple(email_changes),
        )

    def _process_row(
        self,
        *,
        enrollment: Any,
        batch: Any,
        row: tuple,
        source_row: int,
        mapping: dict[str, str],
        dni_key: str,
        name_key: str,
        email_key: str,
        required: list,
        email_changes: list[EmailChange],
        known: dict,
        participants: set,
    ) -> str:
        row_data = self._extract_row_data(row, mapping)

        if self._is_empty_row(row_data):
            self._create_row(
                enrollment, None, batch, source_row, row_data, "skipped", "empty_row"
            )
            return "skipped"

        raw_dni = row_data.get(dni_key)
        if raw_dni is None or str(raw_dni).strip() == "":
            self._create_row(
                enrollment, None, batch, source_row, row_data, "error", "dni_ausente"
            )
            return "error"

        dni = str(raw_dni).strip()
        if not DNI_PATTERN.match(dni):
            self._create_row(
                enrollment, None, batch, source_row, row_data, "error", "invalid_dni"
            )
            return "error"

        person, previous_email = self._persons.resolve(
            dni=dni,
            full_name=str(row_data.get(name_key) or "").strip(),
            email=str(row_data.get(email_key) or "").strip(),
            known=known,
        )
        if previous_email is not None:
            self._audit.create(
                action="person_email_updated",
                entity_type="Person",
                entity_id=person.id,
                metadata={"previous": previous_email, "new": person.email},
            )
            email_changes.append(
                EmailChange(
                    source_row=source_row,
                    dni=dni,
                    full_name=person.full_name,
                    previous=previous_email,
                    new=person.email,
                )
            )

        missing = self._first_missing_required(required, row_data)
        if missing is not None:
            participants.add(person.id)
            self._create_row(
                enrollment,
                person,
                batch,
                source_row,
                row_data,
                "error",
                f"required_field_missing:{missing}",
            )
            return "error"

        if person.id in participants:
            self._create_row(
                enrollment,
                person,
                batch,
                source_row,
                row_data,
                "skipped",
                "duplicate_in_excel",
            )
            return "skipped"

        participants.add(person.id)
        self._create_row(
            enrollment, person, batch, source_row, row_data, "pending", ""
        )
        return "pending"

    def _create_row(
        self,
        enrollment: Any,
        person: Any,
        batch: Any,
        source_row: int,
        row_data: dict,
        status: str,
        error_message: str,
    ) -> None:
        self._person_enrollments.create(
            enrollment=enrollment,
            person=person,
            batch=batch,
            source_row=source_row,
            row_data=row_data,
            status=status,
            error_message=error_message,
        )

    @staticmethod
    def _extract_row_data(row: tuple, mapping: dict[str, str]) -> dict:
        row_data: dict = {}
        for column, field_key in mapping.items():
            index = column_index_from_string(column) - 1
            row_data[field_key] = row[index] if index < len(row) else None
        return row_data

    @staticmethod
    def _is_empty_row(row_data: dict) -> bool:
        return all(
            value is None or str(value).strip() == "" for value in row_data.values()
        )

    @staticmethod
    def _field_key(definitions: list, source_path: str, default: str) -> str:
        for definition in definitions:
            if definition.source == "person" and definition.source_path == source_path:
                return definition.key
        return default

    @staticmethod
    def _first_missing_required(required: list, row_data: dict) -> str | None:
        for definition in required:
            value = row_data.get(definition.key)
            if value is None or str(value).strip() == "":
                return definition.key
        return None
