"""API tests for individual participants and XLSX template (RF-03, RF-04)."""
from io import BytesIO

import pytest
from django.contrib.auth import get_user_model
from openpyxl import load_workbook
from rest_framework.test import APIClient

from apps.persistence.models import (
    CertificateType,
    Enrollment,
    FieldDefinition,
    PersonEnrollment,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.rf("RF-03"),
    pytest.mark.rf("RF-04"),
]

XLSX_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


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


def _ctype_with_fields():
    ctype = CertificateType.objects.create(code="PY", name="Python")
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


def _enrollment(status="draft"):
    ctype = _ctype_with_fields()
    return Enrollment.objects.create(
        certificate_type=ctype, name="Promo", status=status
    )


def test_template_download_has_one_column_per_field(auth_client):
    enrollment = _enrollment()
    response = auth_client.get(
        f"/api/v1/enrollments/{enrollment.id}/template.xlsx"
    )
    assert response.status_code == 200
    assert response["Content-Type"] == XLSX_CONTENT_TYPE

    workbook = load_workbook(BytesIO(response.content))
    headers = [cell.value for cell in workbook.active[1]]
    assert set(headers) == {"DNI", "Nombre", "Nota"}


def test_template_download_without_fields_returns_409(auth_client):
    ctype = CertificateType.objects.create(code="EMPTY", name="Empty")
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo")
    response = auth_client.get(
        f"/api/v1/enrollments/{enrollment.id}/template.xlsx"
    )
    assert response.status_code == 409
    assert response.json()["code"] == "certificate_type_has_no_fields"


def test_add_participant_creates_pending_enrollment(auth_client):
    enrollment = _enrollment()
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/participants",
        {"values": {"dni": "12345678", "nombre": "Ana", "nota": "18"}},
        format="json",
    )
    assert response.status_code == 201
    assert response.json()["status"] == "pending"
    assert PersonEnrollment.objects.count() == 1


def test_add_participant_duplicate_returns_409(auth_client):
    enrollment = _enrollment()
    payload = {"values": {"dni": "12345678", "nombre": "Ana", "nota": "18"}}
    auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/participants", payload, format="json"
    )
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/participants", payload, format="json"
    )
    assert response.status_code == 409
    assert response.json()["code"] == "duplicate_participant"


def test_add_participant_invalid_dni_returns_400(auth_client):
    enrollment = _enrollment()
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/participants",
        {"values": {"dni": "12", "nombre": "Ana", "nota": "18"}},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_dni"


def test_add_participant_missing_required_returns_400(auth_client):
    enrollment = _enrollment()
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/participants",
        {"values": {"dni": "12345678", "nombre": "Ana"}},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["code"] == "required_field_missing"


def test_add_participant_on_ready_enrollment_succeeds(auth_client):
    enrollment = _enrollment(status="ready")
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/participants",
        {"values": {"dni": "12345678", "nombre": "Ana", "nota": "18"}},
        format="json",
    )
    assert response.status_code == 201
    assert response.json()["status"] == "pending"


def test_add_participant_on_issued_enrollment_succeeds(auth_client):
    enrollment = _enrollment(status="issued")
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/participants",
        {"values": {"dni": "12345678", "nombre": "Ana", "nota": "18"}},
        format="json",
    )
    assert response.status_code == 201
    assert response.json()["status"] == "pending"


def test_add_participant_while_issuing_returns_409(auth_client):
    enrollment = _enrollment(status="issuing")
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/participants",
        {"values": {"dni": "12345678", "nombre": "Ana", "nota": "18"}},
        format="json",
    )
    assert response.status_code == 409
    assert response.json()["code"] == "enrollment_not_editable"


def test_update_person_data(auth_client):
    from apps.persistence.models import Person

    person = Person.objects.create(dni="12345678", full_name="Ana", email="")
    response = auth_client.patch(
        f"/api/v1/persons/{person.id}",
        {"full_name": "Ana María", "email": "ana@example.com"},
        format="json",
    )

    assert response.status_code == 200
    person.refresh_from_db()
    assert person.full_name == "Ana María"
    assert person.email == "ana@example.com"


def test_update_person_duplicate_dni_returns_409(auth_client):
    from apps.persistence.models import Person

    Person.objects.create(dni="11111111", full_name="Uno")
    person = Person.objects.create(dni="22222222", full_name="Dos")
    response = auth_client.patch(
        f"/api/v1/persons/{person.id}", {"dni": "11111111"}, format="json"
    )

    assert response.status_code == 409
    assert response.json()["code"] == "dni_already_exists"


def test_retry_failed_person_enrollment(auth_client):
    from apps.persistence.models import Person, PersonEnrollment

    enrollment = _enrollment()
    person = Person.objects.create(dni="33333333", full_name="Tres")
    person_enrollment = PersonEnrollment.objects.create(
        enrollment=enrollment,
        person=person,
        source_row=1,
        status="error",
        error_message="boom",
        row_data={},
    )
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}"
        f"/person-enrollments/{person_enrollment.id}/retry"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "pending"
    person_enrollment.refresh_from_db()
    assert person_enrollment.error_message == ""


def test_retry_non_error_returns_409(auth_client):
    from apps.persistence.models import Person, PersonEnrollment

    enrollment = _enrollment()
    person = Person.objects.create(dni="44444444", full_name="Cuatro")
    person_enrollment = PersonEnrollment.objects.create(
        enrollment=enrollment,
        person=person,
        source_row=1,
        status="pending",
        row_data={},
    )
    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}"
        f"/person-enrollments/{person_enrollment.id}/retry"
    )

    assert response.status_code == 409
    assert response.json()["code"] == "participant_not_error"


def _participant(enrollment, dni, status="pending"):
    from apps.persistence.models import Person

    person = Person.objects.create(dni=dni, full_name=f"Persona {dni}")
    return PersonEnrollment.objects.create(
        enrollment=enrollment,
        person=person,
        source_row=PersonEnrollment.objects.count() + 1,
        status=status,
    )


def _listed_dnis(client, enrollment, query):
    response = client.get(f"/api/v1/enrollments/{enrollment.id}/person-enrollments{query}")
    assert response.status_code == 200
    return [row["dni"] for row in response.json()["results"]]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("?dni=71771466", ["71771466"]),
        ("?dni=7177", ["71771466"]),
        ("?dni=%2012345678%20", ["12345678"]),
        ("?dni=99999999", []),
        ("?dni=", ["71771466", "12345678"]),
        ("?dni=1&status=issued", ["12345678"]),
    ],
)
def test_list_participants_filters_by_dni(auth_client, query, expected):
    enrollment = _enrollment()
    _participant(enrollment, "71771466")
    _participant(enrollment, "12345678", status="issued")

    assert _listed_dnis(auth_client, enrollment, query) == expected
