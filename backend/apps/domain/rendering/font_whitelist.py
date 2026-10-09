"""Whitelist of fonts allowed for deterministic rendering (RN-07.3).

Only built-in PDF fonts are enabled by default. If full Unicode support is
needed, package the DejaVu `.ttf` files under `apps/domain/rendering/fonts/`
and register them here (system fonts are never used).
"""
from pathlib import Path

from apps.domain.exceptions import DomainError

FONTS_DIR = Path(__file__).resolve().parent / "fonts"

WHITELIST: dict[str, str] = {
    "Helvetica": "Helvetica",
    "Helvetica-Bold": "Helvetica-Bold",
    "Helvetica-Oblique": "Helvetica-Oblique",
    "Helvetica-BoldOblique": "Helvetica-BoldOblique",
    "Times-Roman": "Times-Roman",
    "Times-Bold": "Times-Bold",
    "Times-Italic": "Times-Italic",
    "Times-BoldItalic": "Times-BoldItalic",
    "Courier": "Courier",
    "Courier-Bold": "Courier-Bold",
    "Courier-Oblique": "Courier-Oblique",
    "Courier-BoldOblique": "Courier-BoldOblique",
}

# root family -> (plain, bold, italic, bold+italic)
_STYLE_MAP: dict[str, tuple[str, str, str, str]] = {
    "Helvetica": (
        "Helvetica",
        "Helvetica-Bold",
        "Helvetica-Oblique",
        "Helvetica-BoldOblique",
    ),
    "Times": (
        "Times-Roman",
        "Times-Bold",
        "Times-Italic",
        "Times-BoldItalic",
    ),
    "Times-Roman": (
        "Times-Roman",
        "Times-Bold",
        "Times-Italic",
        "Times-BoldItalic",
    ),
    "Courier": (
        "Courier",
        "Courier-Bold",
        "Courier-Oblique",
        "Courier-BoldOblique",
    ),
}


def resolve(font_family: str) -> str:
    """Return the standard font name or the packaged .ttf path."""
    try:
        return WHITELIST[font_family]
    except KeyError as exc:
        raise DomainError("font_not_allowed") from exc


def _root_family(font_family: str) -> str:
    base = font_family
    for suffix in ("-BoldOblique", "-BoldItalic", "-Bold", "-Oblique", "-Italic"):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
            break
    return base


def resolve_style(font_family: str, bold: bool = False, italic: bool = False) -> str:
    """Return the standard font name for a family plus bold/italic flags.

    Style suffixes already present in `font_family` (e.g. `Helvetica-Bold`)
    are treated as defaults and combined with the explicit flags.
    """
    styles = _STYLE_MAP.get(_root_family(font_family))
    if styles is None:
        return resolve(font_family)
    effective_bold = bold or "-Bold" in font_family
    effective_italic = italic or "-Oblique" in font_family or "-Italic" in font_family
    if effective_bold and effective_italic:
        return styles[3]
    if effective_bold:
        return styles[1]
    if effective_italic:
        return styles[2]
    return styles[0]
