"""ReportLab composer for non-presigned templates (ADR-005).

Deterministic output (RNF-03): `rl_config.invariant = 1`, fixed metadata,
fixed layer order `(z_index, id)` and fixed rounding of ratio -> points.
"""
import io
from decimal import Decimal

from reportlab import rl_config
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas as canvas_module

from apps.domain.rendering.font_whitelist import resolve

from .base import DrawCommand
from .metadata import (
    FIXED_AUTHOR,
    FIXED_CREATOR,
    FIXED_PRODUCER,
    FIXED_SUBJECT,
    FIXED_TITLE,
)

rl_config.invariant = 1

MIN_FONT_SIZE = 4.0


class ReportLabComposer:
    """Draw field text and images on a blank page of the version's size."""

    def compose(self, template_version, draw_commands: list[DrawCommand]) -> bytes:
        width = float(template_version.width_pt)
        height = float(template_version.height_pt)
        buffer = io.BytesIO()
        pdf = canvas_module.Canvas(buffer, pagesize=(width, height))
        pdf.setTitle(FIXED_TITLE)
        pdf.setAuthor(FIXED_AUTHOR)
        pdf.setSubject(FIXED_SUBJECT)
        pdf.setCreator(FIXED_CREATOR)
        pdf.setProducer(FIXED_PRODUCER)
        for command in sorted(draw_commands, key=lambda c: (c.page, c.z_index)):
            self._draw(pdf, command, width, height)
        pdf.showPage()
        pdf.save()
        return buffer.getvalue()

    def _draw(self, pdf, command: DrawCommand, width: float, height: float) -> None:
        x = self._to_pt(command.x_ratio, width)
        y_top = self._to_pt(command.y_ratio, height)
        w = self._to_pt(command.w_ratio, width)
        h = self._to_pt(command.h_ratio, height)
        y = height - y_top - h  # ratios are top-left based; PDF origin is bottom-left
        if command.kind == "image":
            self._draw_image(pdf, command, x, y, w, h)
        else:
            self._draw_text(pdf, command, x, y, w, h)

    @staticmethod
    def _to_pt(ratio, dimension) -> float:
        return float(Decimal(str(ratio)) * Decimal(str(dimension)))

    def _draw_text(self, pdf, command: DrawCommand, x, y, w, h) -> None:
        font = resolve(command.font_family)
        size = float(command.font_size_pt)
        line_height = float(command.line_height) if command.line_height else 1.2
        if command.overflow == "shrink":
            size = self._apply_shrink(command.text, font, size, w)
        lines = (
            simpleSplit(command.text, font, size, w)
            if command.overflow == "wrap"
            else [command.text]
        )

        pdf.saveState()
        pdf.setFillColor(HexColor(command.color_hex))
        pdf.setFont(font, size)
        if command.overflow == "clip":
            path = pdf.beginPath()
            path.rect(x, y, w, h)
            pdf.clipPath(path, stroke=0, fill=0)

        total_height = size * line_height * len(lines)
        if command.valign == "middle":
            baseline = y + (h + total_height) / 2 - size
        elif command.valign == "bottom":
            baseline = y + total_height - size
        else:
            baseline = y + h - size

        for index, line in enumerate(lines):
            line_width = pdfmetrics.stringWidth(line, font, size)
            if command.align == "center":
                line_x = x + (w - line_width) / 2
            elif command.align == "right":
                line_x = x + w - line_width
            else:
                line_x = x
            pdf.drawString(line_x, baseline - index * size * line_height, line)
        pdf.restoreState()

    @staticmethod
    def _draw_image(pdf, command: DrawCommand, x, y, w, h) -> None:
        if not command.data:
            return
        image = ImageReader(io.BytesIO(command.data))
        pdf.drawImage(image, x, y, width=w, height=h, mask="auto")

    @staticmethod
    def _apply_shrink(text: str, font: str, size: float, max_width: float) -> float:
        """Reduce the font size until the text fits, down to MIN_FONT_SIZE.

        If it still does not fit at MIN_FONT_SIZE, the text is drawn anyway
        (never truncated): the content is legally important (RN-07.2).
        """
        size = float(size)
        while size > MIN_FONT_SIZE and pdfmetrics.stringWidth(
            text, font, size
        ) > max_width:
            size -= 0.5
        return size
