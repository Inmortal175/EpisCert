"""pypdf overlay composer for pre-signed templates (ADR-005)."""
import io

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, ByteStringObject

from .base import DrawCommand
from .metadata import DEFAULT_PDF_METADATA, PdfMetadata
from .reportlab_composer import ReportLabComposer

FIXED_ID = "00000000000000000000000000000000"


class OverlayComposer:
    """Overlay field content onto an existing (pre-signed) PDF via pypdf."""

    def __init__(self, pdf_loader=None) -> None:
        self._pdf_loader = pdf_loader

    def compose(
        self,
        template_version,
        draw_commands: list[DrawCommand],
        metadata: PdfMetadata = DEFAULT_PDF_METADATA,
    ) -> bytes:
        base_bytes = self._pdf_loader(template_version.pdf_uri)
        overlay_bytes = ReportLabComposer().compose(
            template_version, draw_commands, metadata=metadata
        )

        reader = PdfReader(io.BytesIO(base_bytes))
        overlay = PdfReader(io.BytesIO(overlay_bytes))
        writer = PdfWriter()
        for index, page in enumerate(reader.pages):
            if index < len(overlay.pages):
                page.merge_page(overlay.pages[index])
            writer.add_page(page)

        writer.add_metadata(metadata.as_info_dict())
        fixed_id = ByteStringObject(FIXED_ID.encode())
        writer._ID = ArrayObject([fixed_id, fixed_id])
        buffer = io.BytesIO()
        writer.write(buffer)
        return buffer.getvalue()
