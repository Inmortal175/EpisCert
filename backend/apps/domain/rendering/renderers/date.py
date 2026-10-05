from datetime import date, datetime
from typing import Any

from apps.domain.exceptions import DomainError
from apps.domain.rendering.paragraph_formatter import ParagraphFormatter

from .base import RenderResult

_TOKENS = (("yyyy", "%Y"), ("MM", "%m"), ("dd", "%d"))


def _to_strftime(date_format: str) -> str:
    result = date_format
    for token, directive in _TOKENS:
        result = result.replace(token, directive)
    return result


class DateRenderer:
    """Render date fields using ParagraphFormat.date_format (default dd/MM/yyyy)."""

    def supports(self, field_definition: Any) -> bool:
        return getattr(field_definition, "data_type", None) == "date"

    def render(self, value: Any, paragraph_format: Any) -> RenderResult:
        if value is None or value == "":
            text = ""
        else:
            parsed = self._parse(value)
            date_format = getattr(paragraph_format, "date_format", None) or "dd/MM/yyyy"
            text = parsed.strftime(_to_strftime(date_format))
        text = ParagraphFormatter().apply(text, paragraph_format)
        return RenderResult(
            text=text,
            font_family=paragraph_format.font_family,
            font_size_pt=paragraph_format.font_size_pt,
        )

    @staticmethod
    def _parse(value: Any) -> date:
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        try:
            return date.fromisoformat(str(value))
        except ValueError as exc:
            raise DomainError("invalid_date") from exc
