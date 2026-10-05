from decimal import Decimal
from typing import Any

from apps.domain.rendering.paragraph_formatter import ParagraphFormatter

from .base import RenderResult


class NumberRenderer:
    """Render numeric fields (int, float, Decimal); optional `decimals` hint."""

    def supports(self, field_definition: Any) -> bool:
        return getattr(field_definition, "data_type", None) == "number"

    def render(self, value: Any, paragraph_format: Any) -> RenderResult:
        if value is None or value == "":
            text = ""
        else:
            decimals = getattr(paragraph_format, "decimals", None)
            if decimals is not None:
                text = f"{Decimal(str(value)):.{decimals}f}"
            else:
                text = str(value)
        text = ParagraphFormatter().apply(text, paragraph_format)
        return RenderResult(
            text=text,
            font_family=paragraph_format.font_family,
            font_size_pt=paragraph_format.font_size_pt,
        )
