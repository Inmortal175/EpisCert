"""Unit tests for the font whitelist (pure)."""
import pytest

from apps.domain.exceptions import DomainError
from apps.domain.rendering.font_whitelist import WHITELIST, resolve, resolve_style


def test_resolve_helvetica():
    assert resolve("Helvetica") == "Helvetica"


def test_resolve_unknown_raises():
    with pytest.raises(DomainError, match="font_not_allowed"):
        resolve("Comic Sans MS")


def test_whitelist_contains_required_fonts():
    for font in ("Helvetica", "Times-Roman", "Courier"):
        assert font in WHITELIST


def test_resolve_style_applies_bold_and_italic():
    assert resolve_style("Helvetica", bold=True) == "Helvetica-Bold"
    assert resolve_style("Helvetica", italic=True) == "Helvetica-Oblique"
    assert (
        resolve_style("Times-Roman", bold=True, italic=True) == "Times-BoldItalic"
    )


def test_resolve_style_strips_existing_style_suffix():
    assert resolve_style("Helvetica-Bold", italic=True) == "Helvetica-BoldOblique"
