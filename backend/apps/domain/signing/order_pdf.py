"""PDF de la orden de emisión (RF-26, RN-26.3). Una hoja A4, determinista (RNF-03).

La orden es lo que firman con su DNIe de 1 a 4 personas. Muestra lo que la firma compromete
(promoción, tipo de certificado, versión de plantilla, cantidad de participantes y la raíz de
Merkle de sus datos) y deja un recuadro por cada firma. No lleva scripts ni acciones (RNF-31) y
termina en `%%EOF` para que las firmas PAdES se añadan como actualizaciones incrementales.
"""
import io
import re
from dataclasses import dataclass
from datetime import date

from reportlab import rl_config
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas as canvas_module

from apps.domain.exceptions import DomainError
from apps.domain.institution.identity import DEFAULT_ENTITY_NAME
from apps.domain.rendering.composers.metadata import PdfMetadata
from apps.domain.signing.rules import validate_required_signatures
from apps.domain.text import nfc

rl_config.invariant = 1

PAGE_WIDTH_PT = 595.2756  # A4
PAGE_HEIGHT_PT = 841.8898
MARGIN_PT = 56.0
CONTENT_WIDTH_PT = PAGE_WIDTH_PT - 2 * MARGIN_PT
LABEL_WIDTH_PT = 130.0
VALUE_WIDTH_PT = CONTENT_WIDTH_PT - LABEL_WIDTH_PT
LINE_HEIGHT_PT = 13.0

BOX_HEIGHT_PT = 80.0
_BOX_MIN_Y = 100.0  # fila inferior de recuadros
_ROW_STEP_PT = 150.0  # alto de recuadro + etiqueta arriba + firmante designado abajo

_HEX64 = re.compile(r"[0-9a-f]{64}")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]+")

Box = tuple[float, float, float, float]  # x, y (desde abajo), ancho, alto


@dataclass(frozen=True)
class OrderPdfSlot:
    number: int
    role: str = ""
    designated_name: str = ""


@dataclass(frozen=True)
class OrderPdfContent:
    entity_name: str
    order_code: str
    enrollment_name: str
    certificate_type_name: str
    template_version_id: str
    template_version_sha256: str
    participants_count: int
    data_root: str
    created_on: date
    slots: tuple[OrderPdfSlot, ...]


def slot_boxes(count: int) -> list[Box]:
    """Recuadros de firma: una fila de 1 a 3, o una cuadrícula de 2x2 para 4."""
    validate_required_signatures(count)
    if count == 4:
        width, columns = 200.0, 2
    elif count == 3:
        width, columns = 150.0, 3
    else:
        width, columns = 200.0, count
    gap = (CONTENT_WIDTH_PT - columns * width) / (columns + 1) if columns > 1 else 0.0
    boxes: list[Box] = []
    for index in range(count):
        row, column = divmod(index, columns)
        if columns == 1:
            x = (PAGE_WIDTH_PT - width) / 2
        else:
            x = MARGIN_PT + gap + column * (width + gap)
        # La primera fila va arriba: así la firma 1 queda antes que la 3 al leer el documento.
        rows = (count + columns - 1) // columns
        y = _BOX_MIN_Y + (rows - 1 - row) * _ROW_STEP_PT
        boxes.append((x, y, width, BOX_HEIGHT_PT))
    return boxes


def _text(value: str) -> str:
    """Una línea sin controles y solo con caracteres que la fuente estándar (cp1252) dibuja."""
    flat = _CONTROL.sub(" ", nfc(value)).strip()
    return flat.encode("cp1252", errors="replace").decode("cp1252")


def _wrap(value: str, font: str, size: float, width: float, max_lines: int) -> list[str]:
    lines = simpleSplit(_text(value), font, size, width) or [""]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip()[: max(len(lines[-1]) - 1, 0)] + "…"
    return lines


def _validate(content: OrderPdfContent) -> None:
    for field in ("order_code", "certificate_type_name", "enrollment_name"):
        if not _text(getattr(content, field)):
            raise DomainError("invalid_order_content", f"El campo «{field}» es obligatorio.")
    validate_required_signatures(len(content.slots))
    if [slot.number for slot in content.slots] != list(range(1, len(content.slots) + 1)):
        raise DomainError(
            "invalid_signature_slots", "Los espacios de firma deben numerarse 1, 2, 3...."
        )
    if not isinstance(content.data_root, str) or not _HEX64.fullmatch(content.data_root):
        raise DomainError("invalid_data_root", "La raíz de los datos debe ser un SHA-256 en hex.")
    if not isinstance(content.template_version_sha256, str) or not _HEX64.fullmatch(
        content.template_version_sha256
    ):
        raise DomainError("invalid_template_hash", "La huella de la plantilla debe ser SHA-256 en hex.")
    if (
        isinstance(content.participants_count, bool)
        or not isinstance(content.participants_count, int)
        or content.participants_count < 1
    ):
        raise DomainError("invalid_participants_count", "La orden debe cubrir al menos un participante.")


def _signature_count_label(count: int) -> str:
    return "1 firma" if count == 1 else f"{count} firmas"


def render_issuance_order_pdf(content: OrderPdfContent) -> bytes:
    _validate(content)
    entity = _text(content.entity_name) or DEFAULT_ENTITY_NAME
    metadata = PdfMetadata(
        author=entity,
        title=f"Orden de emisión {_text(content.order_code)}",
        subject="Orden de emisión de certificados",
    )
    buffer = io.BytesIO()
    pdf = canvas_module.Canvas(buffer, pagesize=(PAGE_WIDTH_PT, PAGE_HEIGHT_PT))
    pdf.setTitle(metadata.title)
    pdf.setAuthor(metadata.author)
    pdf.setSubject(metadata.subject)
    pdf.setCreator(metadata.creator)
    pdf.setProducer(metadata.producer)

    y = PAGE_HEIGHT_PT - MARGIN_PT
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(MARGIN_PT, y, "ORDEN DE EMISIÓN DE CERTIFICADOS")
    y -= 22
    pdf.setFont("Courier-Bold", 12)
    pdf.drawString(MARGIN_PT, y, _text(content.order_code))
    y -= 24
    pdf.setFont("Helvetica-Bold", 12)
    for line in _wrap(entity, "Helvetica-Bold", 12, CONTENT_WIDTH_PT, 2):
        pdf.drawString(MARGIN_PT, y, line)
        y -= 16
    pdf.setLineWidth(0.6)
    pdf.line(MARGIN_PT, y + 6, PAGE_WIDTH_PT - MARGIN_PT, y + 6)
    y -= 14

    rows = (
        ("Promoción", content.enrollment_name, "Helvetica", 10, 2),
        ("Tipo de certificado", content.certificate_type_name, "Helvetica", 10, 2),
        ("Fecha de la orden", content.created_on.strftime("%d/%m/%Y"), "Helvetica", 10, 1),
        ("Participantes", str(content.participants_count), "Helvetica", 10, 1),
        ("Firmas requeridas", _signature_count_label(len(content.slots)), "Helvetica", 10, 1),
        ("Versión de plantilla", content.template_version_id, "Courier", 9, 1),
        ("Huella de la plantilla", content.template_version_sha256, "Courier", 9, 1),
        ("Raíz de los datos", content.data_root, "Courier", 9, 1),
    )
    for label, value, font, size, max_lines in rows:
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(MARGIN_PT, y, label)
        pdf.setFont(font, size)
        for line in _wrap(value, font, size, VALUE_WIDTH_PT, max_lines):
            pdf.drawString(MARGIN_PT + LABEL_WIDTH_PT, y, line)
            y -= LINE_HEIGHT_PT
        y -= 5

    y -= 6
    statement = (
        f"Con mi firma digital autorizo la emisión de {content.participants_count} "
        f"certificado(s) de «{content.certificate_type_name}» a los participantes de la "
        f"promoción «{content.enrollment_name}». Los datos de cada participante quedan "
        "comprometidos por la raíz criptográfica indicada: cualquier cambio posterior en la "
        "lista, los datos o la plantilla invalida esta orden."
    )
    pdf.setFont("Helvetica", 10)
    for line in _wrap(statement, "Helvetica", 10, CONTENT_WIDTH_PT, 6):
        pdf.drawString(MARGIN_PT, y, line)
        y -= LINE_HEIGHT_PT

    pdf.setLineWidth(0.8)
    for slot, (x, box_y, width, height) in zip(content.slots, slot_boxes(len(content.slots)), strict=True):
        pdf.rect(x, box_y, width, height)
        title = f"Firma {slot.number}"
        if _text(slot.role):
            title = f"{title} — {_text(slot.role)}"
        pdf.setFont("Helvetica-Bold", 9)
        for index, line in enumerate(_wrap(title, "Helvetica-Bold", 9, width, 2)):
            pdf.drawString(x, box_y + height + 8 + index * 11, line)
        if _text(slot.designated_name):
            pdf.setFont("Helvetica", 8)
            designated = f"Firmante designado: {slot.designated_name}"
            pdf.drawString(x, box_y - 12, _wrap(designated, "Helvetica", 8, width, 1)[0])

    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
