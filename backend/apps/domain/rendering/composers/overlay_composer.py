"""pypdf overlay composer for pre-signed templates (ADR-005)."""
import io

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, ByteStringObject, NameObject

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
            _drop_signatures(page)
            if index < len(overlay.pages):
                page.merge_page(overlay.pages[index])
            writer.add_page(page)

        writer.add_metadata(metadata.as_info_dict())
        fixed_id = ByteStringObject(FIXED_ID.encode())
        writer._ID = ArrayObject([fixed_id, fixed_id])
        buffer = io.BytesIO()
        writer.write(buffer)
        return buffer.getvalue()


def _drop_signatures(page) -> None:
    """Quita las firmas digitales de la plantilla (RN-09.22).

    Una firma sella los bytes del archivo original: al reescribir el PDF quedaría rota
    y el lector la mostraría como dañada.
    """
    annotations = page.get("/Annots")
    if annotations is None:
        return
    page[NameObject("/Annots")] = ArrayObject(
        [ref for ref in annotations.get_object() if not _is_signature(ref.get_object())]
    )


def _is_signature(annotation) -> bool:
    if annotation.get("/Subtype") != "/Widget":
        return False
    field = annotation
    while "/FT" not in field and "/Parent" in field:
        field = field["/Parent"].get_object()
    return field.get("/FT") == "/Sig"
