from typing import Any

from apps.domain.rendering.paragraph_formatter import ParagraphFormatter

from .base import RenderResult


class TextRenderer:
    """Render text fields (prefix/suffix/uppercase from ParagraphFormat)."""

    def supports(self, field_definition: Any) -> bool:
        return getattr(field_definition, "data_type", None) == "text"

    def render(self, value: Any, paragraph_format: Any) -> RenderResult:
        raw = "" if value is None else str(value)
        text = ParagraphFormatter().apply(raw, paragraph_format)
        return RenderResult(
            text=text,
            font_family=paragraph_format.font_family,
            font_size_pt=paragraph_format.font_size_pt,
        )
