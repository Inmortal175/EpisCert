"""RN-09.22: una plantilla firmada digitalmente no deja una firma rota en el certificado."""
import io

import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    ByteStringObject,
    DictionaryObject,
    NameObject,
    NumberObject,
    TextStringObject,
)
from reportlab.pdfgen import canvas

from apps.domain.rendering.composers.overlay_composer import OverlayComposer

pytestmark = pytest.mark.rf("RF-09")


class _Version:
    width_pt = 300
    height_pt = 200
    pdf_uri = "mem://template.pdf"


def _signed_template() -> bytes:
    """PDF de una página con texto, un campo de firma ya firmado y un enlace."""
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer, pagesize=(300, 200))
    page.drawString(20, 150, "FONDO")
    page.linkURL("https://example.com", (20, 20, 100, 40))
    page.save()

    writer = PdfWriter(clone_from=io.BytesIO(buffer.getvalue()))
    signature = writer._add_object(
        DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Sig"),
                NameObject("/ByteRange"): ArrayObject([NumberObject(n) for n in (0, 1, 2, 3)]),
                NameObject("/Contents"): ByteStringObject(b"0\x00"),
            }
        )
    )
    widget = writer._add_object(
        DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Annot"),
                NameObject("/Subtype"): NameObject("/Widget"),
                NameObject("/FT"): NameObject("/Sig"),
                NameObject("/T"): TextStringObject("Signature1"),
                NameObject("/Rect"): ArrayObject([NumberObject(n) for n in (150, 20, 280, 80)]),
                NameObject("/V"): signature,
            }
        )
    )
    writer.pages[0][NameObject("/Annots")].append(widget)
    writer._root_object[NameObject("/AcroForm")] = DictionaryObject(
        {NameObject("/Fields"): ArrayObject([widget])}
    )
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def test_overlay_drops_the_signature_that_would_be_broken():
    template = _signed_template()

    result = OverlayComposer(pdf_loader=lambda _: template).compose(_Version(), [])

    page = PdfReader(io.BytesIO(result)).pages[0]
    subtypes = [ref.get_object()["/Subtype"] for ref in page.get("/Annots", [])]
    assert b"/ByteRange" not in result
    assert subtypes == ["/Link"]
    assert "FONDO" in page.extract_text()
