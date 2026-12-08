"""API tests for the ingestion errors CSV (RF-04, T-099)."""
import json
from io import BytesIO

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook
from rest_framework.test import APIClient

from apps.persistence.models import CertificateType, Enrollment, FieldDefinition

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-04")]

MAPPING = {"A": "dni", "B": "nombre", "C": "nota"}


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


def _ctype():
    ctype = CertificateType.objects.create(code="PY", name="Python")
    FieldDefinition.objects.create(
        certificate_type=ctype, key="dni", label="DNI", source="person",
        source_path="dni", data_type="text", required=True,
    )
    FieldDefinition.objects.create(
        certificate_type=ctype, key="nota", label="Nota", source="enrollment",
        source_path="nota", data_type="text", required=True,
    )
    return ctype


def _xlsx(rows):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["DNI", "Nombre", "Nota"])
    for row in rows:
        sheet.append(row)
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _upload(client, enrollment_id, rows):
    upload = SimpleUploadedFile(
        "data.xlsx", _xlsx(rows), content_type="application/vnd.ms-excel"
    )
    return client.post(
        f"/api/v1/enrollments/{enrollment_id}/upload",
        {"file": upload, "mapping": json.dumps(MAPPING)},
        format="multipart",
    )


def test_upload_returns_errors_csv_url_when_there_are_errors(auth_client):
    ctype = _ctype()
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo")
    response = _upload(auth_client, enrollment.id, [["12345678", "Ana", "18"], ["12", "Bad", "0"]])
    assert response.status_code == 202
    body = response.json()
    assert body["error_rows"] == 1
    assert body["errors_csv_url"].endswith("/errors.csv")


def test_errors_csv_lists_failed_rows(auth_client):
    ctype = _ctype()
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo")
    body = _upload(
        auth_client, enrollment.id, [["12345678", "Ana", "18"], ["12", "Bad", "0"]]
    ).json()
    response = auth_client.get(body["errors_csv_url"])
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/csv")
    text = response.content.decode("utf-8-sig")
    assert "source_row" in text
    assert "invalid_dni" in text
    assert "12345678" not in text  # only failing rows are exported


def test_upload_without_errors_has_null_csv_url(auth_client):
    ctype = _ctype()
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo")
    body = _upload(auth_client, enrollment.id, [["12345678", "Ana", "18"]]).json()
    assert body["error_rows"] == 0
    assert body["errors_csv_url"] is None


def test_errors_csv_unknown_batch_returns_404(auth_client):
    ctype = _ctype()
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo")
    response = auth_client.get(
        f"/api/v1/enrollments/{enrollment.id}/batches/"
        "00000000-0000-0000-0000-000000000000/errors.csv"
    )
    assert response.status_code == 404


def test_upload_lists_email_changes(auth_client):
    from apps.persistence.models import Person

    ctype = _ctype()
    enrollment = Enrollment.objects.create(certificate_type=ctype, name="Promo")
    Person.objects.create(dni="12345678", full_name="Ana", email="old@example.com")
    upload = SimpleUploadedFile(
        "data.xlsx",
        _xlsx([["12345678", "Ana", "18", "new@example.com"]]),
        content_type="application/vnd.ms-excel",
    )

    response = auth_client.post(
        f"/api/v1/enrollments/{enrollment.id}/upload",
        {"file": upload, "mapping": json.dumps({**MAPPING, "D": "email"})},
        format="multipart",
    )

    assert response.json()["email_changes"] == [
        {
            "source_row": 1,
            "dni": "12345678",
            "full_name": "Ana",
            "previous": "old@example.com",
            "new": "new@example.com",
        }
    ]
