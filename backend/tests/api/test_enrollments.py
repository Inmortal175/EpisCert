"""API tests for enrollments (RF-03, RF-04, RF-05, RF-09)."""
import json
from io import BytesIO

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook
from rest_framework.test import APIClient

from apps.persistence.models import (
    Asset,
    Certificate,
    CertificateType,
    Enrollment,
    FieldDefinition,
    FieldPlacement,
    ImagePlacement,
    ParagraphFormat,
    Person,
    PersonEnrollment,
    Template,
    TemplateVersion,
)

pytestmark = pytest.mark.django_db

MAPPING = {"A": "dni", "B": "nombre", "C": "nota"}


@pytest.fixture
def auth_client(db):
    get_user_model().objects.create_user(
        username="admin", password="secret-pass-123"
    )
    client = APIClient()
    client.post(
        "/api/v1/auth/login",
        {"username": "admin", "password": "secret-pass-123"},
        format="json",
    )
    return client


def _make_xlsx(headers, rows):
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(headers)
    for row in rows:
        worksheet.append(row)
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _ctype_with_fields(code="PY"):
    ctype = CertificateType.objects.create(code=code, name=code)
    FieldDefinition.objects.create(
        certificate_type=ctype, key="dni", label="DNI", source="person",
        source_path="dni", data_type="text", required=True,
    )
    FieldDefinition.objects.create(
        certificate_type=ctype, key="nombre", label="Nombre", source="person",
        source_path="full_name", data_type="text", required=True,
    )
    FieldDefinition.objects.create(
        certificate_type=ctype, key="nota", label="Nota", source="enrollment",
        source_path="nota", data_type="text", required=True,
    )
    return ctype


def _published_setup(*, status="ready"):
    ctype = _ctype_with_fields()
    template = Template.objects.create(certificate_type=ctype, name="Diploma")
    version = TemplateVersion.objects.create(
        template=template, version=1, pdf_uri="s3://x", pdf_sha256="0" * 64,
        page_count=1, width_pt=595.0, height_pt=842.0, pdf_presigned=False,
    )
    field = FieldDefinition.objects.get(certificate_type=ctype, key="nombre")
    placement = FieldPlacement.objects.create(
        template_version=version, field_definition=field, page=1,
        x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)
    qr_asset = Asset.objects.create(
        kind="qr", uri="qr://x", sha256="0" * 64, mime="image/png"
    )
    ImagePlacement.objects.create(
        template_version=version, asset=qr_asset, page=1,
        x_ratio=0.8, y_ratio=0.8, w_ratio=0.15, h_ratio=0.1,
    )
    version.publish()
    enrollment = Enrollment.objects.create(
        certificate_type=ctype, name="Promo 2025-1", status=status
    )
    person = Person.objects.create(dni="12345678", full_name="Juan Pérez")
    person_enrollment = PersonEnrollment.objects.create(
        enrollment=enrollment, person=person, source_row=1, status="pending",
        row_data={"nota": "18"},
    )
    return {
        "ctype": ctype,
        "enrollment": enrollment,
        "pe": person_enrollment,
        "version": version,
    }


def test_list_enrollments(auth_client):
    ctype = CertificateType.objects.create(code="PY", name="Python")
    Enrollment.objects.create(certificate_type=ctype, name="Promo A")
    Enrollment.objects.create(certificate_type=ctype, name="Promo B")
    response = auth_client.get("/api/v1/enrollments")
    assert response.status_code == 200
    assert response.json()["count"] == 2


def test_create_enrollment(auth_client):
    ctype = CertificateType.objects.create(code="PY", name="Python")
    response = auth_client.post(
        "/api/v1/enrollments",
        {"certificate_type_id": str(ctype.id), "name": "Promo 2025-1"},
        format="json",
    )
    assert response.status_code == 201
    assert response.json()["status"] == "draft"


def test_retrieve_enrollment_with_counts(auth_client):
    ctype = CertificateType.objects.create(code="PY", name="Python")
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo")
    person = Person.objects.create(dni="1", full_name="A")
    PersonEnrollment.objects.create(
        enrollment=enrollment, person=person, source_row=1, status="pending"
    )
    response = auth_client.get(f"/api/v1/enrollments/{enrollment.id}")
    assert response.status_code == 200
    assert response.json()["counts"]["total"] == 1
    assert response.json()["counts"]["pending"] == 1


def test_upload_excel_creates_batch(auth_client):
    ctype = _ctype_with_fields()
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo")
    data = _make_xlsx(
        ["DNI", "Nombre", "Nota"], [["12345678", "Juan Pérez", "18"]]
    )
    upload = SimpleUploadedFile("data.xlsx", data, content_type="application/vnd.ms-excel")
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/upload",
        {"file": upload, "mapping": json.dumps(MAPPING)},
        format="multipart",
    )
    assert response.status_code == 202
    assert response.json()["ok_rows"] == 1


def test_upload_excel_invalid_file_returns_400(auth_client):
    ctype = _ctype_with_fields()
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo")
    upload = SimpleUploadedFile("bad.xlsx", b"not an xlsx", content_type="application/vnd.ms-excel")
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/upload",
        {"file": upload, "mapping": json.dumps(MAPPING)},
        format="multipart",
    )
    assert response.status_code == 400


def test_mark_ready_requires_published_template(auth_client):
    ctype = _ctype_with_fields()
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo")
    person = Person.objects.create(dni="1", full_name="A")
    PersonEnrollment.objects.create(
        enrollment=enrollment, person=person, source_row=1, status="pending"
    )
    response = auth_client.post(f"/api/v1/enrollments/{enrollment.id}/mark-ready")
    assert response.status_code == 409
    assert response.json()["code"] == "enrollment_has_no_published_template"


def test_mark_ready_requires_pending_person_enrollments(auth_client):
    data = _published_setup(status="draft")
    PersonEnrollment.objects.filter(enrollment=data["enrollment"]).delete()
    response = auth_client.post(
        f"/api/v1/enrollments/{data['enrollment'].id}/mark-ready"
    )
    assert response.status_code == 409
    assert response.json()["code"] == "enrollment_has_no_pending_person_enrollments"


def test_mark_ready_transitions_to_ready(auth_client):
    data = _published_setup(status="draft")
    response = auth_client.post(
        f"/api/v1/enrollments/{data['enrollment'].id}/mark-ready"
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_list_person_enrollments(auth_client):
    data = _published_setup(status="draft")
    response = auth_client.get(
        f"/api/v1/enrollments/{data['enrollment'].id}/person-enrollments"
    )
    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_list_person_enrollments_filter_status(auth_client):
    data = _published_setup(status="draft")
    response = auth_client.get(
        f"/api/v1/enrollments/{data['enrollment'].id}/person-enrollments?status=issued"
    )
    assert response.json()["count"] == 0


def test_issue_creates_certificates(auth_client, storage_tmp):
    data = _published_setup()
    response = auth_client.post(f"/api/v1/enrollments/{data['enrollment'].id}/issue")
    assert response.status_code == 200
    assert response.json()["issued"] == 1
    assert Certificate.objects.count() == 1


def test_issue_is_idempotent(auth_client, storage_tmp):
    data = _published_setup()
    auth_client.post(f"/api/v1/enrollments/{data['enrollment'].id}/issue")
    data["enrollment"].status = "ready"
    data["enrollment"].save(update_fields=["status"])
    response = auth_client.post(f"/api/v1/enrollments/{data['enrollment'].id}/issue")
    assert response.status_code == 200
    assert response.json()["issued"] == 0
    assert Certificate.objects.count() == 1


def test_issue_returns_batch_result(auth_client, storage_tmp):
    data = _published_setup()
    response = auth_client.post(f"/api/v1/enrollments/{data['enrollment'].id}/issue")
    body = response.json()
    for key in ("enrollment_id", "issued", "errors", "skipped", "error_details"):
        assert key in body


def test_requires_authentication(db):
    client = APIClient()
    assert client.get("/api/v1/enrollments").status_code == 401


def test_person_enrollment_response_includes_holder_info(auth_client):
    # Endpoint admin: debe mostrar datos relevantes (no UUIDs), sin row_data.
    data = _published_setup(status="draft")
    response = auth_client.get(
        f"/api/v1/enrollments/{data['enrollment'].id}/person-enrollments"
    )
    assert response.status_code == 200
    row = response.json()["results"][0]
    assert row["full_name"] == "Juan Pérez"
    assert row["dni"] == "12345678"
    assert "row_data" in row


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_issue_with_required_signed_order_and_no_order_returns_409_problem(auth_client, storage_tmp):
    from apps.application.registry import get_repository

    get_repository("institution_settings").set_signed_order_required(True)
    data = _published_setup()
    response = auth_client.post(f"/api/v1/enrollments/{data['enrollment'].id}/issue")
    assert response.status_code == 409
    body = response.json()
    assert body["code"] == "signed_order_required"
    assert "orden de emisión firmada" in body["detail"]
    assert Certificate.objects.count() == 0
