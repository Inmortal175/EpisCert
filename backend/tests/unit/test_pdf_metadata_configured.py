"""Metadatos del PDF configurables (RF-25, RN-25.8). Pruebas unitarias del render."""
import io
from types import SimpleNamespace

import pytest
from pypdf import PdfReader

from apps.domain.institution.identity import InstitutionIdentity
from apps.domain.rendering.composers.metadata import PdfMetadata
from apps.domain.rendering.composers.reportlab_composer import ReportLabComposer


@pytest.mark.rf("RF-25")
def test_reportlab_composer_uses_configured_author():
    version = SimpleNamespace(width_pt=595.0, height_pt=842.0)

    pdf = ReportLabComposer().compose(version, [], metadata=PdfMetadata(author="Entidad Demo"))

    assert PdfReader(io.BytesIO(pdf)).metadata.author == "Entidad Demo"


@pytest.mark.rf("RF-25")
def test_pdf_metadata_keeps_producer_by_default():
    version = SimpleNamespace(width_pt=595.0, height_pt=842.0)

    pdf = ReportLabComposer().compose(version, [])

    assert PdfReader(io.BytesIO(pdf)).metadata.producer == "Certificate System"


@pytest.mark.rf("RF-25")
def test_institution_identity_pdf_metadata_uses_configured_author():
    assert InstitutionIdentity(pdf_author="Entidad Demo").pdf_metadata().author == "Entidad Demo"
    assert InstitutionIdentity().pdf_metadata().author == "Certificate System"
    assert InstitutionIdentity().pdf_metadata().producer == "Certificate System"
