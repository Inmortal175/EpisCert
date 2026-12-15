"""RN-03.9 y RN-07.6: las tildes se conservan aunque lleguen como carácter combinante (NFD)."""
import io
import unicodedata

import pytest
from pypdf import PdfReader

from apps.domain.rendering.composers.base import DrawCommand
from apps.domain.rendering.composers.reportlab_composer import ReportLabComposer
from apps.domain.signing.order_pdf import _text
from apps.persistence.models import Person

NAME = "José Núñez Pérez"
DECOMPOSED = unicodedata.normalize("NFD", NAME)


class _Version:
    width_pt = 600
    height_pt = 200


@pytest.mark.rf("RF-07")
def test_certificate_text_in_nfd_is_drawn_with_its_accents():
    command = DrawCommand(
        kind="text", page=1, z_index=0, x_ratio=0.05, y_ratio=0.3, w_ratio=0.9,
        h_ratio=0.3, text=DECOMPOSED, font_size_pt=20,
    )

    pdf = ReportLabComposer().compose(_Version(), [command])

    assert PdfReader(io.BytesIO(pdf)).pages[0].extract_text().strip() == NAME


@pytest.mark.rf("RF-26")
def test_order_pdf_text_in_nfd_keeps_its_accents():
    assert _text(DECOMPOSED) == NAME


@pytest.mark.django_db
@pytest.mark.rf("RF-03")
def test_person_name_is_stored_in_nfc():
    person = Person.objects.create(dni="12345678", full_name=DECOMPOSED)

    person.refresh_from_db()
    assert person.full_name == NAME
