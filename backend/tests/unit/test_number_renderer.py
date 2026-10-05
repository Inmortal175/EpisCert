"""Unit tests for NumberRenderer (pure)."""
from apps.domain.rendering.renderers.number import NumberRenderer


def test_render_int(make_format):
    assert NumberRenderer().render(18, make_format()).text == "18"


def test_render_float(make_format):
    assert NumberRenderer().render(18.5, make_format()).text == "18.5"


def test_render_none_returns_empty(make_format):
    assert NumberRenderer().render(None, make_format()).text == ""


def test_render_with_decimals_parameter(make_format):
    result = NumberRenderer().render(18.5, make_format(decimals=2))
    assert result.text == "18.50"
