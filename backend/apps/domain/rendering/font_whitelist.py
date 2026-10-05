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
    "Times-Roman": "Times-Roman",
    "Times-Bold": "Times-Bold",
    "Courier": "Courier",
    "Courier-Bold": "Courier-Bold",
}


def resolve(font_family: str) -> str:
    """Return the standard font name or the packaged .ttf path."""
    try:
        return WHITELIST[font_family]
    except KeyError as exc:
        raise DomainError("font_not_allowed") from exc
