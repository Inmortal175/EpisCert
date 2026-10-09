"""API tests for certificates (RF-13, RF-15)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.application.issuance import IssuanceService
from apps.persistence.models import (
    Asset,
    AuditLog,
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


def _issue_certificate(code="PY", name="Python", dni="12345678"):
    ctype = CertificateType.objects.create(code=code, name=name)
    field = FieldDefinition.objects.create(
        certificate_type=ctype, key="nombre", label="Nombre", source="person",
        source_path="full_name", data_type="text", required=True,
    )
    template = Template.objects.create(certificate_type=ctype, name="Diploma")
    version = TemplateVersion.objects.create(
        template=template, version=1, pdf_uri="s3://x", pdf_sha256="0" * 64,
        page_count=1, width_pt=595.0, height_pt=842.0, pdf_presigned=False,
    )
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
        certificate_type=ctype, name="Promo", status="issuing"
    )
    person = Person.objects.create(dni=dni, full_name="Juan Pérez")
    person_enrollment = PersonEnrollment.objects.create(
        enrollment=enrollment, person=person, source_row=1, status="pending",
        row_data={"nota": "18"},
    )
    return IssuanceService().issue(person_enrollment, version)


def test_retrieve_certificate(auth_client, storage_tmp):
    certificate = _issue_certificate()
    response = auth_client.get(f"/api/v1/certificates/{certificate.id}")
    assert response.status_code == 200
    assert response.json()["status"] == "issued"


def test_certificate_response_does_not_expose_snapshot(auth_client, storage_tmp):
    certificate = _issue_certificate()
    response = auth_client.get(f"/api/v1/certificates/{certificate.id}")
    assert "data_snapshot" not in response.json()


def test_download_certificate_returns_pdf(auth_client, storage_tmp):
    certificate = _issue_certificate()
    response = auth_client.get(f"/api/v1/certificates/{certificate.id}/download")
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")


def test_download_nonexistent_certificate_returns_404(auth_client):
    import uuid

    response = auth_client.get(f"/api/v1/certificates/{uuid.uuid4()}/download")
    assert response.status_code == 404


def test_revoke_certificate(auth_client, storage_tmp):
    certificate = _issue_certificate()
    response = auth_client.post(
        f"/api/v1/certificates/{certificate.id}/revoke",
        {"reason": "Error en los datos"},
        format="json",
    )
    assert response.status_code == 200
    assert response.json()["reason"] == "Error en los datos"
    detail = auth_client.get(f"/api/v1/certificates/{certificate.id}")
    assert detail.json()["status"] == "revoked"


def test_revoke_already_revoked_returns_409(auth_client, storage_tmp):
    certificate = _issue_certificate()
    auth_client.post(
        f"/api/v1/certificates/{certificate.id}/revoke",
        {"reason": "Primera revocación"},
        format="json",
    )
    response = auth_client.post(
        f"/api/v1/certificates/{certificate.id}/revoke",
        {"reason": "Segunda revocación"},
        format="json",
    )
    assert response.status_code == 409
    assert response.json()["code"] == "already_revoked"


def test_revoke_records_audit_log(auth_client, storage_tmp):
    certificate = _issue_certificate()
    auth_client.post(
        f"/api/v1/certificates/{certificate.id}/revoke",
        {"reason": "Error en los datos"},
        format="json",
    )
    assert AuditLog.objects.filter(action="certificate_revoked").exists()


def test_requires_authentication(db):
    import uuid

    client = APIClient()
    assert client.get(f"/api/v1/certificates/{uuid.uuid4()}").status_code == 401


def test_list_certificates(auth_client, storage_tmp):
    certificate = _issue_certificate()
    response = auth_client.get("/api/v1/certificates")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["page"] == 1
    assert body["page_size"] == 10
    assert body["results"][0]["id"] == str(certificate.id)
    assert body["results"][0]["status"] == "issued"


def test_list_certificates_includes_holder_and_type(auth_client, storage_tmp):
    _issue_certificate()
    response = auth_client.get("/api/v1/certificates")

    row = response.json()["results"][0]

    assert row["full_name"] == "Juan Pérez"
    assert row["certificate_type_name"]
    assert row["certificate_code"]


def test_list_certificates_filter_status(auth_client, storage_tmp):
    revoked = _issue_certificate(code="PY", dni="11111111")
    _issue_certificate(code="JAVA", name="Java", dni="22222222")
    auth_client.post(
        f"/api/v1/certificates/{revoked.id}/revoke",
        {"reason": "Error en los datos"},
        format="json",
    )

    issued_response = auth_client.get("/api/v1/certificates?status=issued")
    assert issued_response.json()["count"] == 1

    revoked_response = auth_client.get("/api/v1/certificates?status=revoked")
    assert revoked_response.json()["count"] == 1
    assert revoked_response.json()["results"][0]["id"] == str(revoked.id)


def test_list_certificates_filter_certificate_type(auth_client, storage_tmp):
    py = _issue_certificate(code="PY", dni="11111111")
    _issue_certificate(code="JAVA", name="Java", dni="22222222")
    certificate_type_id = py.template_version.template.certificate_type_id

    response = auth_client.get(
        "/api/v1/certificates",
        {"certificate_type_id": str(certificate_type_id)},
    )

    assert response.json()["count"] == 1
    assert response.json()["results"][0]["id"] == str(py.id)


def test_list_certificates_filter_person_enrollment(auth_client, storage_tmp):
    certificate = _issue_certificate()
    response = auth_client.get(
        "/api/v1/certificates",
        {"person_enrollment_id": str(certificate.person_enrollment_id)},
    )
    assert response.json()["count"] == 1
    assert response.json()["results"][0]["id"] == str(certificate.id)
