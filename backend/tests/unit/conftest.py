"""Shared fixtures for pure unit tests."""
from types import SimpleNamespace

import pytest


@pytest.fixture
def make_format():
    def _make(**overrides):
        values = {
            "prefix": "",
            "suffix": "",
            "uppercase": False,
            "font_family": "Helvetica",
            "font_size_pt": 12,
            "date_format": "dd/MM/yyyy",
            "align": "left",
            "valign": "top",
            "overflow": "shrink",
            "color_hex": "#000000",
            "line_height": 1.2,
        }
        values.update(overrides)
        return SimpleNamespace(**values)

    return _make
