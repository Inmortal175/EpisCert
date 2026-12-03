"""Inject the QR image into the composed PDF (RF-09, RN-09.5).

Called by IssuanceService, not by RenderingService. Deterministic output:
ReportLab overlay (invariant) + pypdf with fixed metadata and `/ID`.
"""
import io
from decimal import Decimal

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, ByteStringObject
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from .composers.metadata import DEFAULT_PDF_METADATA, PdfMetadata

FIXED_ID = "00000000000000000000000000000000"


def inject_qr(
    pdf_bytes: bytes,
    qr_png: bytes,
    placement,
    width_pt,
    height_pt,
    metadata: PdfMetadata = DEFAULT_PDF_METADATA,
) -> bytes:
    overlay_bytes = _overlay_page(qr_png, placement, width_pt, height_pt)
    reader = PdfReader(io.BytesIO(pdf_bytes))
    overlay = PdfReader(io.BytesIO(overlay_bytes))
    writer = PdfWriter()
    target_page = placement.page - 1
    for index, page in enumerate(reader.pages):
        if index == target_page:
            page.merge_page(overlay.pages[0])
        writer.add_page(page)

    writer.add_metadata(metadata.as_info_dict())
    fixed_id = ByteStringObject(FIXED_ID.encode())
    writer._ID = ArrayObject([fixed_id, fixed_id])
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def _overlay_page(qr_png: bytes, placement, width_pt, height_pt) -> bytes:
    width = float(width_pt)
    height = float(height_pt)
    x = float(Decimal(str(placement.x_ratio)) * Decimal(str(width)))
    y_top = float(Decimal(str(placement.y_ratio)) * Decimal(str(height)))
    w = float(Decimal(str(placement.w_ratio)) * Decimal(str(width)))
    h = float(Decimal(str(placement.h_ratio)) * Decimal(str(height)))
    y = height - y_top - h

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=(width, height))
    pdf.drawImage(ImageReader(io.BytesIO(qr_png)), x, y, width=w, height=h, mask="auto")
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
