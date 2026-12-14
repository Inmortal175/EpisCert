"""Detección de JavaScript en PDFs sin falsos positivos (RN-06.5, RN-26.12, RNF-31)."""
import io

import pytest
from pypdf import PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject
from reportlab.pdfgen import canvas

from apps.application.pdf_safety import pdf_has_javascript

pytestmark = [pytest.mark.rnf("RNF-31")]


def _plain_pdf(text: str) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pageCompression=0)
    pdf.drawString(72, 700, text)
    pdf.save()
    return buffer.getvalue()


def _pdf_with_open_action_script() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    action = DictionaryObject(
        {
            NameObject("/S"): NameObject("/JavaScript"),
            NameObject("/JS"): TextStringObject("app.alert(1)"),
        }
    )
    writer._root_object[NameObject("/OpenAction")] = writer._add_object(action)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_a_clean_pdf_has_no_javascript():
    assert pdf_has_javascript(_plain_pdf("Certificado")) is False


@pytest.mark.parametrize("text", ["/AA", "/JS", "/Launch", "/OpenAction", "texto /AA y /JS juntos"])
def test_marker_bytes_inside_page_content_are_not_javascript(text):
    pdf = _plain_pdf(text)
    assert text.split()[0].encode() in pdf  # el marcador sí está en los bytes
    assert pdf_has_javascript(pdf) is False


def test_a_real_javascript_open_action_is_detected():
    assert pdf_has_javascript(_pdf_with_open_action_script()) is True


def test_an_unparseable_pdf_is_rejected_for_safety():
    assert pdf_has_javascript(b"%PDF-1.7\nbasura sin estructura\n") is True


# --- Metadatos sensibles de la firma (RN-26.28) ------------------------------------------

from apps.application.pdf_safety import signature_has_sensitive_metadata  # noqa: E402


def _pdf_with_signature_value(**entries: str) -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    value = DictionaryObject({NameObject("/Type"): NameObject("/Sig")})
    for key, text in entries.items():
        value[NameObject(f"/{key}")] = TextStringObject(text)
    field = DictionaryObject(
        {
            NameObject("/FT"): NameObject("/Sig"),
            NameObject("/T"): TextStringObject("Firma1"),
            NameObject("/V"): writer._add_object(value),
        }
    )
    writer._root_object[NameObject("/AcroForm")] = DictionaryObject(
        {NameObject("/Fields"): ArrayObject([writer._add_object(field)])}
    )
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_a_pdf_without_signatures_has_no_sensitive_metadata():
    assert signature_has_sensitive_metadata(_plain_pdf("x")) is False


def test_a_signature_with_only_a_name_is_clean():
    assert signature_has_sensitive_metadata(_pdf_with_signature_value(Name="Ana")) is False


@pytest.mark.parametrize("key", ["Location", "ContactInfo"])
def test_location_and_contact_info_are_sensitive(key):
    assert signature_has_sensitive_metadata(_pdf_with_signature_value(**{key: "Ayacucho"})) is True


def test_empty_location_is_not_sensitive():
    assert signature_has_sensitive_metadata(_pdf_with_signature_value(Location="")) is False


def test_an_unparseable_pdf_is_treated_as_sensitive():
    assert signature_has_sensitive_metadata(b"%PDF-1.7\nbasura\n") is True
