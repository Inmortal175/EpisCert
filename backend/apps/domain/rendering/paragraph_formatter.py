"""Apply ParagraphFormat text decorations (prefix/suffix/uppercase).

Alignment, valign and overflow are the composer's responsibility.
"""
from typing import Any


class ParagraphFormatter:
    def apply(self, text: str, paragraph_format: Any) -> str:
        prefix = getattr(paragraph_format, "prefix", "") or ""
        suffix = getattr(paragraph_format, "suffix", "") or ""
        result = f"{prefix}{text}{suffix}"
        if getattr(paragraph_format, "uppercase", False):
            result = result.upper()
        return result
