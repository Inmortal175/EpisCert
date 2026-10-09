"""API tests for admin edit capabilities (RF-02, RF-03, RF-06, RF-16)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.persistence.models import (
    CertificateType,
    Enrollment,
    FieldDefinition,
    FieldPlacement,
    ParagraphFormat,
    Person,
    PersonEnrollment,
    Template,
    TemplateVersion,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def auth_client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    client = APIClient()
    client.post(
        "/api/v1/auth/login",
        {"username": "admin", "password": "secret-pass-123"},
        format="json",
    )
    return client


def _ctype() -> CertificateType:
    return CertificateType.objects.create(code="EDT", name="Editable")


@pytest.mark.rf("RF-03")
def test_update_enrollment_name(auth_client):
    enrollment = Enrollment.objects.create(certificate_type=_ctype(), name="Vieja")

    response = auth_client.patch(
        f"/api/v1/enrollments/{enrollment.id}", {"name": "Nueva"}, format="json"
    )

    assert response.status_code == 200
    enrollment.refresh_from_db()
    assert enrollment.name == "Nueva"


@pytest.mark.rf("RF-03")
def test_update_enrollment_issue_date_after_issued_returns_409(auth_client):
    enrollment = Enrollment.objects.create(
        certificate_type=_ctype(), name="P", status="issued"
    )

    response = auth_client.patch(
        f"/api/v1/enrollments/{enrollment.id}",
        {"issue_date": "2026-01-01"},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "enrollment_locked"


@pytest.mark.rf("RF-04")
def test_update_person_enrollment_row_data(auth_client):
    enrollment = Enrollment.objects.create(certificate_type=_ctype(), name="P")
    person = Person.objects.create(dni="12345678", full_name="Ana")
    person_enrollment = PersonEnrollment.objects.create(
        enrollment=enrollment, person=person, source_row=1, status="pending",
        row_data={"nota": "10"},
    )

    response = auth_client.patch(
        f"/api/v1/enrollments/{enrollment.id}"
        f"/person-enrollments/{person_enrollment.id}",
        {"row_data": {"nota": "20"}},
        format="json",
    )

    assert response.status_code == 200
    person_enrollment.refresh_from_db()
    assert person_enrollment.row_data == {"nota": "20"}


@pytest.mark.rf("RF-04")
def test_update_person_enrollment_after_issued_returns_409(auth_client):
    enrollment = Enrollment.objects.create(
        certificate_type=_ctype(), name="P", status="issued"
    )
    person = Person.objects.create(dni="87654321", full_name="Bea")
    person_enrollment = PersonEnrollment.objects.create(
        enrollment=enrollment, person=person, source_row=1, status="issued",
        row_data={"nota": "10"},
    )

    response = auth_client.patch(
        f"/api/v1/enrollments/{enrollment.id}"
        f"/person-enrollments/{person_enrollment.id}",
        {"row_data": {"nota": "20"}},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "participant_locked"


@pytest.mark.rf("RF-02")
def test_update_field_definition(auth_client):
    ctype = _ctype()
    field = FieldDefinition.objects.create(
        certificate_type=ctype, key="nombre", label="Nombre", source="person",
        source_path="full_name", data_type="text", required=True,
    )

    response = auth_client.patch(
        f"/api/v1/certificate-types/{ctype.id}/fields/{field.id}",
        {"label": "Nombre completo"},
        format="json",
    )

    assert response.status_code == 200
    field.refresh_from_db()
    assert field.label == "Nombre completo"


@pytest.mark.rf("RF-02")
def test_delete_field_with_placements_returns_409(auth_client):
    ctype = _ctype()
    field = FieldDefinition.objects.create(
        certificate_type=ctype, key="nombre", label="Nombre", source="person",
        source_path="full_name", data_type="text", required=True,
    )
    template = Template.objects.create(certificate_type=ctype, name="T")
    version = TemplateVersion.objects.create(
        template=template, version=1, pdf_uri="s3://x", pdf_sha256="0" * 64,
        page_count=1, width_pt=595.0, height_pt=842.0, pdf_presigned=False,
    )
    placement = FieldPlacement.objects.create(
        template_version=version, field_definition=field, page=1,
        x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)

    response = auth_client.delete(
        f"/api/v1/certificate-types/{ctype.id}/fields/{field.id}"
    )

    assert response.status_code == 409
    assert response.json()["code"] == "field_has_placements"


@pytest.mark.rf("RF-06")
def test_update_template_name(auth_client):
    template = Template.objects.create(certificate_type=_ctype(), name="Vieja")

    response = auth_client.patch(
        f"/api/v1/templates/{template.id}", {"name": "Nueva"}, format="json"
    )

    assert response.status_code == 200
    template.refresh_from_db()
    assert template.name == "Nueva"
