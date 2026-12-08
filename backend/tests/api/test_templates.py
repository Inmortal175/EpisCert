"""API tests for templates, versions and placements (RF-06, RF-08)."""
from io import BytesIO

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from rest_framework.test import APIClient

from apps.application.registry import get_repository
from apps.persistence.models import (
    CertificateType,
    FieldDefinition,
    FieldPlacement,
    ParagraphFormat,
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


def _make_pdf() -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(10, 10, "x")
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def _ctype_with_field(code="PY"):
    ctype = CertificateType.objects.create(code=code, name=code)
    field = FieldDefinition.objects.create(
        certificate_type=ctype, key="nombre", label="Nombre", source="person",
        source_path="full_name", data_type="text", required=True,
    )
    return ctype, field


def _template_with_version(*, publish=False):
    ctype, field = _ctype_with_field()
    template = Template.objects.create(certificate_type=ctype, name="Diploma")
    version = TemplateVersion.objects.create(
        template=template, version=1, pdf_uri="s3://x", pdf_sha256="0" * 64,
        page_count=1, width_pt=595.0, height_pt=842.0, pdf_presigned=False,
    )
    if publish:
        placement = FieldPlacement.objects.create(
            template_version=version, field_definition=field, page=1,
            x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
        )
        ParagraphFormat.objects.create(field_placement=placement)
        version.publish()
    return {"ctype": ctype, "field": field, "template": template, "version": version}


def _placement_payload(field_definition_id, **ratios):
    return {
        "kind": "field",
        "field_definition_id": str(field_definition_id),
        "page": 1,
        "x_ratio": "0.1",
        "y_ratio": "0.2",
        "w_ratio": "0.4",
        "h_ratio": "0.05",
        **ratios,
    }


def test_list_templates(auth_client):
    ctype, _ = _ctype_with_field()
    Template.objects.create(certificate_type=ctype, name="A")
    Template.objects.create(certificate_type=ctype, name="B")
    response = auth_client.get("/api/v1/templates")
    assert response.status_code == 200
    assert response.json()["count"] == 2


def test_create_template(auth_client):
    ctype, _ = _ctype_with_field()
    response = auth_client.post(
        "/api/v1/templates",
        {"certificate_type_id": str(ctype.id), "name": "Diploma"},
        format="json",
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Diploma"


def test_list_template_versions(auth_client):
    data = _template_with_version()
    response = auth_client.get(f"/api/v1/templates/{data['template'].id}/versions")
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_create_version_with_valid_pdf(auth_client, storage_tmp):
    ctype, _ = _ctype_with_field()
    template = Template.objects.create(certificate_type=ctype, name="Diploma")
    upload = SimpleUploadedFile("t.pdf", _make_pdf(), content_type="application/pdf")
    response = auth_client.post(
        f"/api/v1/templates/{template.id}/versions",
        {"pdf": upload, "pdf_presigned": "false"},
        format="multipart",
    )
    assert response.status_code == 201
    assert response.json()["version"] == 1


def test_create_version_with_invalid_pdf_returns_400(auth_client, storage_tmp):
    ctype, _ = _ctype_with_field()
    template = Template.objects.create(certificate_type=ctype, name="Diploma")
    upload = SimpleUploadedFile("t.pdf", b"not a pdf", content_type="application/pdf")
    response = auth_client.post(
        f"/api/v1/templates/{template.id}/versions",
        {"pdf": upload},
        format="multipart",
    )
    assert response.status_code == 400


def test_create_version_with_js_embedded_returns_400(auth_client, storage_tmp):
    ctype, _ = _ctype_with_field()
    template = Template.objects.create(certificate_type=ctype, name="Diploma")
    upload = SimpleUploadedFile(
        "t.pdf", _make_pdf() + b"/JavaScript", content_type="application/pdf"
    )
    response = auth_client.post(
        f"/api/v1/templates/{template.id}/versions",
        {"pdf": upload},
        format="multipart",
    )
    assert response.status_code == 400


def test_create_version_allows_pdf_with_js_bytes_outside_actions(
    auth_client, storage_tmp
):
    """Un PDF con los bytes `/JS` en un comentario no es JavaScript embebido."""
    ctype, _ = _ctype_with_field()
    template = Template.objects.create(certificate_type=ctype, name="Diploma")
    upload = SimpleUploadedFile(
        "t.pdf",
        _make_pdf() + b"\n% /JS /AA (no es una accion)\n",
        content_type="application/pdf",
    )
    response = auth_client.post(
        f"/api/v1/templates/{template.id}/versions",
        {"pdf": upload},
        format="multipart",
    )
    assert response.status_code == 201


def test_delete_draft_version(auth_client):
    data = _template_with_version()
    response = auth_client.delete(f"/api/v1/template-versions/{data['version'].id}")
    assert response.status_code == 204


def test_delete_published_version_returns_409(auth_client):
    data = _template_with_version(publish=True)
    response = auth_client.delete(f"/api/v1/template-versions/{data['version'].id}")
    assert response.status_code == 409


def test_create_field_placement(auth_client):
    data = _template_with_version()
    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/placements",
        _placement_payload(data["field"].id),
        format="json",
    )
    assert response.status_code == 201
    assert response.json()["z_index"] == 0


def test_create_field_placement_with_paragraph_format(auth_client):
    data = _template_with_version()
    payload = _placement_payload(data["field"].id)
    payload["paragraph_format"] = {"align": "center", "font_size_pt": "30"}
    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/placements",
        payload,
        format="json",
    )
    assert response.status_code == 201
    assert response.json()["paragraph_format"] is not None
    assert float(response.json()["paragraph_format"]["font_size_pt"]) == 30.0


def test_create_field_placement_with_rotation_and_styles(auth_client):
    data = _template_with_version()
    payload = _placement_payload(data["field"].id, rotation="45.00")
    payload["paragraph_format"] = {
        "bold": True,
        "italic": True,
        "underline": True,
    }
    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/placements",
        payload,
        format="json",
    )
    assert response.status_code == 201
    body = response.json()
    assert float(body["rotation"]) == 45.0
    assert body["paragraph_format"]["bold"] is True
    assert body["paragraph_format"]["italic"] is True
    assert body["paragraph_format"]["underline"] is True


def test_create_field_placement_out_of_bounds_returns_400(auth_client):
    data = _template_with_version()
    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/placements",
        _placement_payload(data["field"].id, x_ratio="0.8", w_ratio="0.3"),
        format="json",
    )
    assert response.status_code == 400


def test_create_field_placement_wrong_type_returns_400(auth_client):
    data = _template_with_version()
    _, other_field = _ctype_with_field(code="JAVA")
    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/placements",
        _placement_payload(other_field.id),
        format="json",
    )
    assert response.status_code == 400


def test_create_field_placement_on_published_returns_409(auth_client):
    data = _template_with_version(publish=True)
    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/placements",
        _placement_payload(data["field"].id),
        format="json",
    )
    assert response.status_code == 409


def test_publish_version(auth_client):
    data = _template_with_version()
    placement = FieldPlacement.objects.create(
        template_version=data["version"], field_definition=data["field"], page=1,
        x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)
    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/publish"
    )
    assert response.status_code == 200
    assert response.json()["published_at"] is not None


def test_publish_version_without_placements_returns_409(auth_client):
    data = _template_with_version()
    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/publish"
    )
    assert response.status_code == 409


def test_publish_already_published_returns_409(auth_client):
    data = _template_with_version(publish=True)
    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/publish"
    )
    assert response.status_code == 409


def test_preview_returns_pdf(auth_client):
    data = _template_with_version()
    placement = FieldPlacement.objects.create(
        template_version=data["version"], field_definition=data["field"], page=1,
        x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)
    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/preview",
        {"sample_data": {"nombre": "Juan"}},
        format="json",
    )
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"


def test_preview_includes_uploaded_background(auth_client, storage_tmp):
    data = _template_with_version()
    placement = FieldPlacement.objects.create(
        template_version=data["version"], field_definition=data["field"], page=1,
        x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)

    buffer = BytesIO()
    base = canvas.Canvas(buffer, pagesize=(595.0, 842.0))
    base.drawString(40, 400, "FONDO-PREVIEW")
    base.showPage()
    base.save()
    storage = get_repository("storage")
    uri = storage.save(buffer.getvalue(), "templates/base.pdf")
    TemplateVersion.objects.filter(id=data["version"].id).update(
        pdf_uri=uri, pdf_presigned=False
    )

    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/preview",
        {"sample_data": {"nombre": "Juan"}},
        format="json",
    )

    assert response.status_code == 200
    text = PdfReader(BytesIO(response.content)).pages[0].extract_text()
    assert "FONDO-PREVIEW" in text
    assert "Juan" in text


def test_requires_authentication(db):
    client = APIClient()
    assert client.get("/api/v1/templates").status_code == 401


def _upload_version(auth_client, template):
    upload = SimpleUploadedFile("t.pdf", _make_pdf(), content_type="application/pdf")
    response = auth_client.post(
        f"/api/v1/templates/{template.id}/versions",
        {"pdf": upload, "pdf_presigned": "false"},
        format="multipart",
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_get_pdf_returns_application_pdf(auth_client, storage_tmp):
    ctype, _ = _ctype_with_field()
    template = Template.objects.create(certificate_type=ctype, name="Diploma")
    version_id = _upload_version(auth_client, template)

    response = auth_client.get(f"/api/v1/template-versions/{version_id}/pdf")

    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response["Content-Disposition"].startswith("inline")
    assert "max-age=0" in response["Cache-Control"]
    assert response.content.startswith(b"%PDF-")


def test_get_pdf_missing_file_returns_404(auth_client):
    data = _template_with_version()
    version = data["version"]
    version.pdf_uri = "file:///nonexistent/path/v1.pdf"
    version.save(update_fields=["pdf_uri"])

    response = auth_client.get(f"/api/v1/template-versions/{version.id}/pdf")

    assert response.status_code == 404


def test_patch_placement_updates_fields(auth_client):
    data = _template_with_version()
    placement = FieldPlacement.objects.create(
        template_version=data["version"], field_definition=data["field"], page=1,
        x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)

    response = auth_client.patch(
        f"/api/v1/template-versions/{data['version'].id}/placements/{placement.id}",
        {"x_ratio": "0.5", "w_ratio": "0.2"},
        format="json",
    )

    assert response.status_code == 200
    assert float(response.json()["x_ratio"]) == 0.5
    placement.refresh_from_db()
    assert float(placement.x_ratio) == 0.5


def test_patch_placement_invalid_bounds_returns_400(auth_client):
    data = _template_with_version()
    placement = FieldPlacement.objects.create(
        template_version=data["version"], field_definition=data["field"], page=1,
        x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)

    response = auth_client.patch(
        f"/api/v1/template-versions/{data['version'].id}/placements/{placement.id}",
        {"x_ratio": "0.9", "w_ratio": "0.3"},
        format="json",
    )

    assert response.status_code == 400


def test_patch_placement_invalid_paragraph_format_returns_400(auth_client):
    data = _template_with_version()
    placement = FieldPlacement.objects.create(
        template_version=data["version"], field_definition=data["field"], page=1,
        x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)

    response = auth_client.patch(
        f"/api/v1/template-versions/{data['version'].id}/placements/{placement.id}",
        {"paragraph_format": {"align": "diagonal"}},
        format="json",
    )

    assert response.status_code == 400


def test_delete_placement_removes_it(auth_client):
    data = _template_with_version()
    placement = FieldPlacement.objects.create(
        template_version=data["version"], field_definition=data["field"], page=1,
        x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)

    response = auth_client.delete(
        f"/api/v1/template-versions/{data['version'].id}/placements/{placement.id}"
    )

    assert response.status_code == 204
    assert not FieldPlacement.objects.filter(id=placement.id).exists()


def test_patch_on_published_returns_409(auth_client):
    data = _template_with_version(publish=True)
    placement = data["version"].field_placements.first()

    response = auth_client.patch(
        f"/api/v1/template-versions/{data['version'].id}/placements/{placement.id}",
        {"x_ratio": "0.5"},
        format="json",
    )

    assert response.status_code == 409


def test_delete_on_published_returns_409(auth_client):
    data = _template_with_version(publish=True)
    placement = data["version"].field_placements.first()

    response = auth_client.delete(
        f"/api/v1/template-versions/{data['version'].id}/placements/{placement.id}"
    )

    assert response.status_code == 409


def test_activate_version_endpoint(auth_client):
    from apps.application.template_version import TemplateVersionService

    data = _template_with_version(publish=True)
    service = TemplateVersionService()
    v2 = service.clone_version(data["template"].id)
    service.publish(v2.id)

    versions = auth_client.get(
        f"/api/v1/templates/{data['template'].id}/versions"
    ).json()
    by_id = {item["id"]: item for item in versions}
    assert by_id[str(v2.id)]["is_active"] is True
    assert by_id[str(data["version"].id)]["is_active"] is False

    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/activate"
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is True

    versions = auth_client.get(
        f"/api/v1/templates/{data['template'].id}/versions"
    ).json()
    by_id = {item["id"]: item for item in versions}
    assert by_id[str(data["version"].id)]["is_active"] is True
    assert by_id[str(v2.id)]["is_active"] is False


def test_activate_draft_returns_409(auth_client):
    data = _template_with_version()

    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/activate"
    )

    assert response.status_code == 409
    assert response.json()["code"] == "version_not_published"


def _qr_placement(version):
    from apps.persistence.models import Asset, ImagePlacement

    asset = Asset.objects.create(
        kind="qr", uri="qr://singleton", sha256="0" * 64, mime="image/png"
    )
    return ImagePlacement.objects.create(
        template_version=version, asset=asset, page=1,
        x_ratio=0.7, y_ratio=0.7, w_ratio=0.2, h_ratio=0.14,
    )


@pytest.mark.rf("RF-06")
def test_placements_list_exposes_asset_kind_for_image_placements(auth_client):
    data = _template_with_version()
    _qr_placement(data["version"])
    response = auth_client.get(
        f"/api/v1/template-versions/{data['version'].id}/placements"
    )
    assert response.status_code == 200
    images = response.json()["image_placements"]
    assert [image["asset_kind"] for image in images] == ["qr"]


@pytest.mark.rf("RF-18")
def test_preview_draws_simulated_qr_in_qr_placement(auth_client):
    data = _template_with_version()
    placement = FieldPlacement.objects.create(
        template_version=data["version"], field_definition=data["field"], page=1,
        x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)
    _qr_placement(data["version"])

    response = auth_client.post(
        f"/api/v1/template-versions/{data['version'].id}/preview",
        {"sample_data": {"nombre": "Juan"}},
        format="json",
    )

    assert response.status_code == 200
    page = PdfReader(BytesIO(response.content)).pages[0]
    assert len(page.images) == 1, "la vista previa debe incluir el QR simulado"
