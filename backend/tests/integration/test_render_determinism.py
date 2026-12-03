"""Determinism tests for RenderingService (RNF-03, INV-08).

The same (template_version, data_snapshot) must produce byte-identical
PDFs. These tests are mandatory: without determinism the system cannot
guarantee verifiability.
"""
import io
import random
from hashlib import sha256
from types import SimpleNamespace

import pytest
from pypdf import PdfReader

from apps.domain.rendering import RenderingService
from apps.domain.rendering.composers.metadata import (
    FIXED_CREATOR,
    FIXED_DATE,
    FIXED_PRODUCER,
)

pytestmark = pytest.mark.django_db


def _snapshot():
    return {
        "template_version_id": "tv",
        "field_keys": ["nombre", "nota"],
        "system_fields": {},
        "values": {"nombre": "Juan Pérez", "nota": "18"},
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
    return {"version": version}


def test_render_is_deterministic(setup):
    service = RenderingService()
    hashes = {
        sha256(service.render(setup["version"], _snapshot(), [])).hexdigest()
        for _ in range(10)
    }
    assert len(hashes) == 1


def test_render_independent_of_field_order(setup):
    service = RenderingService()
    original = service.render(setup["version"], _snapshot(), [])

    placements = list(setup["version"].field_placements.all())
    random.shuffle(placements)
    proxy = SimpleNamespace(
        pdf_presigned=setup["version"].pdf_presigned,
        width_pt=setup["version"].width_pt,
        height_pt=setup["version"].height_pt,
        field_placements=placements,
    )
    shuffled = service.render(proxy, _snapshot(), [])

    assert sha256(original).hexdigest() == sha256(shuffled).hexdigest()


def test_render_metadata_has_no_variable_dates(setup):
    service = RenderingService()
    first = PdfReader(io.BytesIO(service.render(setup["version"], _snapshot(), [])))
    second = PdfReader(io.BytesIO(service.render(setup["version"], _snapshot(), [])))

    first_meta = first.metadata
    second_meta = second.metadata
    assert first_meta.get("/CreationDate") == second_meta.get("/CreationDate")
    assert first_meta.get("/ModDate") == second_meta.get("/ModDate")
    assert first_meta.get("/CreationDate") == FIXED_DATE
    assert first_meta.get("/ModDate") == FIXED_DATE


def test_render_metadata_has_fixed_producer(setup):
    pdf = RenderingService().render(setup["version"], _snapshot(), [])
    metadata = PdfReader(io.BytesIO(pdf)).metadata
    assert metadata.get("/Producer") == FIXED_PRODUCER
    assert metadata.get("/Creator") == FIXED_CREATOR


# Actualizado al agregar rotación por placement (T-118): el composer ahora
# envuelve cada comando en saveState/restoreState (q/Q), lo que cambia el
# stream de contenido. El render sigue siendo determinista.
# Actualizado en la iteración 35 (RF-25, RN-25.2): el autor por defecto pasa de
# "UNSCH" (fijo en código) a "Certificate System" (valor neutro configurable).
# Solo cambia el campo /Author; el render sigue siendo determinista.
REFERENCE_SHA256 = "8a0c70d5d87da7e65c529821bcaf3dc1b229f9631c5482e8695b15fb695952fa"


@pytest.fixture
def golden_version(db):
    """A4 non-presigned version with one field `nombre` (x=.1 y=.2 w=.4 h=.05)."""
    from apps.persistence.models import (
        CertificateType,
        FieldDefinition,
        FieldPlacement,
        ParagraphFormat,
        Template,
        TemplateVersion,
    )

    ctype = CertificateType.objects.create(code="GOLD", name="Gold")
    template = Template.objects.create(certificate_type=ctype, name="Gold")
    version = TemplateVersion.objects.create(
        template=template,
        version=1,
        pdf_uri="s3://x",
        pdf_sha256="0" * 64,
        page_count=1,
        width_pt=595.0,
        height_pt=842.0,
        pdf_presigned=False,
    )
    field = FieldDefinition.objects.create(
        certificate_type=ctype,
        key="nombre",
        label="N",
        source="person",
        source_path="full_name",
        data_type="text",
        required=True,
    )
    placement = FieldPlacement.objects.create(
        template_version=version,
        field_definition=field,
        page=1,
        x_ratio=0.1,
        y_ratio=0.2,
        w_ratio=0.4,
        h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)
    return version


def test_render_reference_hash(golden_version):
    """Golden test: if this changes, something in the render changed.

    If the change is intentional, update REFERENCE_SHA256 with justification.
    """
    pdf = RenderingService().render(
        golden_version, {"values": {"nombre": "Juan Pérez"}}, []
    )
    assert sha256(pdf).hexdigest() == REFERENCE_SHA256
