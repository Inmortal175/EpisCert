from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True)
class DrawCommand:
    page: int
    x_ratio: Any
    y_ratio: Any
    w_ratio: Any
    h_ratio: Any
    z_index: int
    kind: str  # "text" | "image"
    text: str = ""
    font_family: str = "Helvetica"
    font_size_pt: Any = 12
    color_hex: str = "#000000"
    align: str = "left"
    valign: str = "top"
    overflow: str = "shrink"
    line_height: Any = 1.2
    data: bytes | None = None
    mime: str = ""
    rotation: Any = 0
    bold: bool = False
    italic: bool = False
    underline: bool = False


@runtime_checkable
class PdfComposer(Protocol):
    def compose(self, template_version: Any, draw_commands: list[DrawCommand]) -> bytes:
        """Return the composed PDF bytes (without the QR)."""
        ...
