from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True)
class RenderResult:
    text: str
    font_family: str
    font_size_pt: Any


@runtime_checkable
class FieldRenderer(Protocol):
    def supports(self, field_definition: Any) -> bool:
        """Return True if this renderer handles the field's data type."""
        ...

    def render(self, value: Any, paragraph_format: Any) -> RenderResult:
        """Return the formatted text and font metadata for a value."""
        ...
