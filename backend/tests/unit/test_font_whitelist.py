"""Unit tests for the font whitelist (pure)."""
import pytest

from apps.domain.exceptions import DomainError
from apps.domain.rendering.font_whitelist import WHITELIST, resolve


def test_resolve_helvetica():
    assert resolve("Helvetica") == "Helvetica"


def test_resolve_unknown_raises():
    with pytest.raises(DomainError, match="font_not_allowed"):
        resolve("Comic Sans MS")


def test_whitelist_contains_required_fonts():
    for font in ("Helvetica", "Times-Roman", "Courier"):
        assert font in WHITELIST
