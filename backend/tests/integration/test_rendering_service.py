"""Integration tests for RenderingService (US-04, RF-09, ADR-005)."""
import base64
import io

import pytest
from pypdf import PdfReader

from apps.domain.rendering import RenderingService

pytestmark = pytest.mark.django_db

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYPhfDwAChwGA"
    "60e6kgAAAABJRU5ErkJggg=="
)


def make_snapshot(**values):
    return {
        "template_version_id": "tv",
        "field_keys": list(values),
        "system_fields": {},
        "values": values,
    }


@pytest.fixture
def setup(db):
    from apps.persistence.models import (
        CertificateType,
        FieldDefinition,
        FieldPlacement,
        ParagraphFormat,
        Template,
        TemplateVersion,
    )

    ctype = CertificateType.objects.create(code="PY", name="Python")
    template = Template.objects.create(certificate_type=ctype, name="Diploma")
    version = TemplateVersion.objects.create(
        template=template,
        version=1,
        pdf_uri="s3://x.pdf",
        pdf_sha256="0" * 64,
        page_count=1,
        width_pt=595.0,
        height_pt=842.0,
        pdf_presigned=False,
    )
    nombre = FieldDefinition.objects.create(
        certificate_type=ctype,
        key="nombre",
        label="Nombre",
        source="person",
        source_path="full_name",
        data_type="text",
        required=True,
    )
    nota = FieldDefinition.objects.create(
        certificate_type=ctype,
        key="nota",
        label="Nota",
        source="enrollment",
        source_path="nota",
        data_type="text",
        required=True,
    )
    placement_one = FieldPlacement.objects.create(
        template_version=version,
        field_definition=nombre,
        page=1,
        x_ratio=0.1,
        y_ratio=0.2,
        w_ratio=0.4,
        h_ratio=0.05,
        z_index=0,
    )
    ParagraphFormat.objects.create(field_placement=placement_one)
    placement_two = FieldPlacement.objects.create(
        template_version=version,
        field_definition=nota,
        page=1,
        x_ratio=0.1,
        y_ratio=0.3,
        w_ratio=0.2,
        h_ratio=0.05,
        z_index=1,
    )
    ParagraphFormat.objects.create(field_placement=placement_two)
    return {"version": version, "nombre": nombre, "nota": nota, "p1": placement_one}


def _text(pdf_bytes):
    return PdfReader(io.BytesIO(pdf_bytes)).pages[0].extract_text()


def _add_image(version, *, only_if_presigned_false=False):
    from apps.persistence.models import Asset, ImagePlacement

    asset = Asset.objects.create(
        kind="logo", uri="s3://logo.png", sha256="0" * 64, mime="image/png"
    )
    return ImagePlacement.objects.create(
        template_version=version,
        asset=asset,
        page=1,
        x_ratio=0.5,
        y_ratio=0.5,
        w_ratio=0.2,
        h_ratio=0.1,
        only_if_presigned_false=only_if_presigned_false,
    )


def test_render_simple_certificate(setup):
    pdf = RenderingService().render(
        setup["version"], make_snapshot(nombre="Juan Pérez"), []
    )
    assert pdf.startswith(b"%PDF-")


def test_render_multiple_fields(setup):
    pdf = RenderingService().render(
        setup["version"], make_snapshot(nombre="Juan Pérez", nota="18"), []
    )
    text = _text(pdf)
    assert "Juan" in text
    assert "18" in text


def test_render_overflow_shrink(setup):
    from apps.persistence.models import ParagraphFormat

    ParagraphFormat.objects.filter(field_placement=setup["p1"]).update(overflow="shrink")
    long_name = "Nombre extremadamente largo " * 5
    pdf = RenderingService().render(
        setup["version"], make_snapshot(nombre=long_name, nota="18"), []
    )
    assert "Nombre" in _text(pdf)  # drawn even if it cannot shrink to fit


def test_render_presigned_uses_overlay(setup):
    from apps.persistence.models import TemplateVersion

    base_pdf = RenderingService().render(
        setup["version"], make_snapshot(nombre="", nota=""), []
    )
    TemplateVersion.objects.filter(id=setup["version"].id).update(
        pdf_presigned=True, pdf_uri="s3://base.pdf"
    )
    setup["version"].refresh_from_db()

    def loader(uri):
        return base_pdf if uri == "s3://base.pdf" else None

    pdf = RenderingService(asset_loader=loader).render(
        setup["version"], make_snapshot(nombre="Juan Pérez", nota="18"), []
    )
    assert "Juan" in _text(pdf)


def test_render_non_presigned_uses_reportlab(setup):
    pdf = RenderingService().render(
        setup["version"], make_snapshot(nombre="Juan Pérez", nota="18"), []
    )
    reader = PdfReader(io.BytesIO(pdf))
    assert len(reader.pages) == 1
    assert "Juan" in reader.pages[0].extract_text()


def test_render_with_background_overlays_base_pdf(setup):
    from reportlab.pdfgen import canvas as canvas_module

    buffer = io.BytesIO()
    base = canvas_module.Canvas(buffer, pagesize=(595.0, 842.0))
    base.drawString(40, 400, "FONDO-UNICO-E2E")
    base.showPage()
    base.save()
    base_pdf = buffer.getvalue()

    def loader(uri):
        return base_pdf if uri == "s3://x.pdf" else None

    pdf = RenderingService(asset_loader=loader).render(
        setup["version"],
        make_snapshot(nombre="Juan Pérez", nota="18"),
        [],
        with_background=True,
    )

    text = _text(pdf)
    assert "FONDO-UNICO-E2E" in text
    assert "Juan" in text


def test_render_with_asset_loader(setup):
    image = _add_image(setup["version"])
    calls = []

    def loader(uri):
        calls.append(uri)
        return PNG_1X1

    pdf = RenderingService(asset_loader=loader).render(
        setup["version"], make_snapshot(nombre="Juan"), [image]
    )
    assert pdf.startswith(b"%PDF-")
    assert "s3://logo.png" in calls


def test_render_respects_only_if_presigned_false(setup):
    from apps.persistence.models import TemplateVersion

    image = _add_image(setup["version"], only_if_presigned_false=True)
    base_pdf = RenderingService().render(
        setup["version"], make_snapshot(nombre="Juan"), []
    )

    calls = []

    def loader(uri):
        if uri == "s3://base.pdf":
            return base_pdf
        calls.append(uri)
        return PNG_1X1

    # Non-presigned: the image is drawn (loader called).
    RenderingService(asset_loader=loader).render(
        setup["version"], make_snapshot(nombre="Juan"), [image]
    )
    assert "s3://logo.png" in calls

    # Presigned: only_if_presigned_false image is skipped (loader NOT called).
    calls.clear()
    TemplateVersion.objects.filter(id=setup["version"].id).update(
        pdf_presigned=True, pdf_uri="s3://base.pdf"
    )
    setup["version"].refresh_from_db()
    RenderingService(asset_loader=loader).render(
        setup["version"], make_snapshot(nombre="Juan"), [image]
    )
    assert "s3://logo.png" not in calls


def test_render_orders_by_z_index(setup):
    from apps.persistence.models import FieldPlacement

    class CapturingComposer:
        def __init__(self):
            self.commands = None

        def compose(self, template_version, draw_commands):
            self.commands = draw_commands
            return b"%PDF-1.4 captured"

    FieldPlacement.objects.filter(id=setup["p1"].id).update(z_index=5)
    capturing = CapturingComposer()
    service = RenderingService(
        composers={"reportlab": capturing, "overlay": capturing}
    )
    service.render(setup["version"], make_snapshot(nombre="Juan", nota="18"), [])

    z_indexes = [command.z_index for command in capturing.commands]
    assert z_indexes == sorted(z_indexes)
    assert z_indexes == [1, 5]
