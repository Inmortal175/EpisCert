"""Integration tests for ExcelIngestionService (US-01, RF-04)."""
import hashlib
from io import BytesIO

import pytest
from openpyxl import Workbook

from apps.application.excel_ingestion import ExcelIngestionService

pytestmark = pytest.mark.django_db

MAPPING = {"A": "dni", "B": "nombre", "C": "nota"}


def make_xlsx(headers, rows) -> bytes:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(headers)
    for row in rows:
        worksheet.append(row)
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


@pytest.fixture
def setup(db):
    from apps.persistence.models import CertificateType, Enrollment, FieldDefinition

    ctype = CertificateType.objects.create(code="PY", name="Python")
    FieldDefinition.objects.create(
        certificate_type=ctype,
        key="dni",
        label="DNI",
        source="person",
        source_path="dni",
        data_type="text",
        required=True,
    )
    FieldDefinition.objects.create(
        certificate_type=ctype,
        key="nombre",
        label="Nombre",
        source="person",
        source_path="full_name",
        data_type="text",
        required=True,
    )
    FieldDefinition.objects.create(
        certificate_type=ctype,
        key="nota",
        label="Nota",
        source="enrollment",
        source_path="nota",
        data_type="number",
        required=True,
    )
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo 2025-1")
    return {"ctype": ctype, "enrollment": enrollment}


def _ingest(setup, rows):
    data = make_xlsx(["DNI", "Nombre", "Nota"], rows)
    report = ExcelIngestionService().ingest(
        enrollment=setup["enrollment"], file_bytes=data, mapping=MAPPING
    )
    return data, report


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-04")
def test_ingest_creates_enrollment_batch(setup):
    from apps.persistence.models import EnrollmentBatch

    data, _report = _ingest(setup, [["12345678", "Juan Pérez", "18"]])
    batch = EnrollmentBatch.objects.get()
    assert batch.total_rows == 1
    assert batch.file_sha256 == hashlib.sha256(data).hexdigest()


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-04")
def test_ingest_creates_person_enrollments(setup):
    from apps.persistence.models import PersonEnrollment

    _ingest(
        setup,
        [
            ["12345678", "Juan Pérez", "18"],
            ["87654321", "María Quispe", "19"],
            ["11111111", "Pedro Ruiz", "20"],
        ],
    )
    assert PersonEnrollment.objects.filter(status="pending").count() == 3


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-04")
def test_ingest_report_counts(setup):
    _data, report = _ingest(
        setup,
        [
            ["12345678", "Juan Pérez", "18"],
            ["", "", ""],
            ["abc", "Inválido", "1"],
        ],
    )
    assert report.total_rows == 3
    assert report.ok_rows == 1
    assert report.error_rows == 1
    assert report.skipped_rows == 1


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-05")
def test_ingest_reuses_existing_person(setup):
    from apps.persistence.models import Person, PersonEnrollment

    existing = Person.objects.create(dni="12345678", full_name="Juan Pérez")
    _ingest(setup, [["12345678", "Juan Pérez Fernández", "18"]])

    assert Person.objects.filter(dni="12345678").count() == 1
    existing.refresh_from_db()
    assert existing.full_name == "Juan Pérez"
    person_enrollment = PersonEnrollment.objects.get(status="pending")
    assert person_enrollment.person_id == existing.id


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-05")
def test_ingest_creates_person_if_missing(setup):
    from apps.persistence.models import Person

    _ingest(setup, [["99999999", "Nueva Persona", "18"]])
    assert Person.objects.filter(dni="99999999").exists()


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-04")
def test_ingest_marks_error_on_missing_required_field(setup):
    from apps.persistence.models import PersonEnrollment

    _ingest(setup, [["12345678", "Juan Pérez", ""]])
    person_enrollment = PersonEnrollment.objects.get()
    assert person_enrollment.status == "error"
    assert "required_field_missing:nota" in person_enrollment.error_message
    assert person_enrollment.person is not None


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-05")
def test_ingest_marks_error_on_invalid_dni(setup):
    from apps.persistence.models import PersonEnrollment

    _ingest(setup, [["abc", "Juan Pérez", "18"]])
    person_enrollment = PersonEnrollment.objects.get()
    assert person_enrollment.status == "error"
    assert person_enrollment.error_message == "invalid_dni"
    assert person_enrollment.person is None


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-04")
def test_ingest_skips_empty_rows(setup):
    from apps.persistence.models import PersonEnrollment

    _ingest(setup, [["", "", ""]])
    person_enrollment = PersonEnrollment.objects.get()
    assert person_enrollment.status == "skipped"
    assert person_enrollment.error_message == "empty_row"
    assert person_enrollment.person is None


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-04")
def test_ingest_skips_duplicate_in_same_batch(setup):
    from apps.persistence.models import Person, PersonEnrollment

    _ingest(
        setup,
        [
            ["12345678", "Juan Pérez", "18"],
            ["12345678", "Juan Pérez", "19"],
        ],
    )
    assert Person.objects.filter(dni="12345678").count() == 1
    assert PersonEnrollment.objects.filter(status="pending").count() == 1
    skipped = PersonEnrollment.objects.get(status="skipped")
    assert skipped.error_message == "duplicate_in_excel"
    assert skipped.person is not None


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-04")
def test_ingest_is_idempotent_by_file_hash(setup):
    from apps.persistence.models import EnrollmentBatch, PersonEnrollment

    data = make_xlsx(["DNI", "Nombre", "Nota"], [["12345678", "Juan Pérez", "18"]])
    service = ExcelIngestionService()
    first = service.ingest(
        enrollment=setup["enrollment"], file_bytes=data, mapping=MAPPING
    )
    second = service.ingest(
        enrollment=setup["enrollment"], file_bytes=data, mapping=MAPPING
    )

    assert EnrollmentBatch.objects.count() == 1
    assert PersonEnrollment.objects.count() == 1
    assert first.batch_id == second.batch_id
    assert first.ok_rows == second.ok_rows


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-04")
def test_ingest_does_not_execute_formulas(setup):
    from apps.persistence.models import PersonEnrollment

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(["DNI", "Nombre", "Nota"])
    worksheet.append(["12345678", "Juan Pérez", "=1+1"])
    buffer = BytesIO()
    workbook.save(buffer)

    ExcelIngestionService().ingest(
        enrollment=setup["enrollment"], file_bytes=buffer.getvalue(), mapping=MAPPING
    )
    person_enrollment = PersonEnrollment.objects.get()
    assert person_enrollment.row_data["nota"] is None
    assert person_enrollment.row_data["nota"] != "2"


@pytest.mark.rf("RF-04")
@pytest.mark.inv("INV-04")
def test_ingest_person_enrollment_person_null_when_dni_absent(setup):
    from apps.persistence.models import PersonEnrollment

    _ingest(setup, [["", "Juan Pérez", "18"]])
    person_enrollment = PersonEnrollment.objects.get()
    assert person_enrollment.status == "error"
    assert person_enrollment.error_message == "dni_ausente"
    assert person_enrollment.person is None


@pytest.mark.rf("RF-04")
def test_ingest_rejects_invalid_file_format(setup):
    from apps.domain.exceptions import DomainError

    with pytest.raises(DomainError, match="invalid_file_format"):
        ExcelIngestionService().ingest(
            enrollment=setup["enrollment"],
            file_bytes=b"not an xlsx",
            mapping=MAPPING,
        )


@pytest.mark.rf("RF-04")
def test_ingest_blocked_while_issuing(setup):
    from apps.domain.exceptions import DomainError

    setup["enrollment"].status = "issuing"
    setup["enrollment"].save(update_fields=["status"])

    with pytest.raises(DomainError, match="enrollment_not_editable"):
        ExcelIngestionService().ingest(
            enrollment=setup["enrollment"],
            file_bytes=b"not an xlsx",
            mapping=MAPPING,
        )


@pytest.mark.rf("RF-04")
def test_ingest_when_email_changes_reports_previous_and_new(setup):
    from apps.persistence.models import Person

    Person.objects.create(dni="12345678", full_name="Juan Pérez", email="old@example.com")
    Person.objects.create(dni="87654321", full_name="María Quispe", email="same@example.com")
    data = make_xlsx(
        ["DNI", "Nombre", "Nota", "Correo"],
        [
            ["12345678", "Juan Pérez", "18", "new@example.com"],
            ["87654321", "María Quispe", "19", "same@example.com"],
        ],
    )
    service = ExcelIngestionService()
    mapping = {**MAPPING, "D": "email"}

    report = service.ingest(enrollment=setup["enrollment"], file_bytes=data, mapping=mapping)
    repeated = service.ingest(enrollment=setup["enrollment"], file_bytes=data, mapping=mapping)

    assert [(c.source_row, c.dni, c.previous, c.new) for c in report.email_changes] == [
        (1, "12345678", "old@example.com", "new@example.com")
    ]
    assert report.email_changes[0].full_name == "Juan Pérez"
    assert repeated.email_changes == ()
