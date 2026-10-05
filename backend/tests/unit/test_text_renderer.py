"""Unit tests for TextRenderer (pure)."""
from apps.domain.rendering.renderers.text import TextRenderer


def test_render_plain(make_format):
    result = TextRenderer().render("Juan", make_format())
    assert result.text == "Juan"


def test_render_with_prefix_suffix(make_format):
    result = TextRenderer().render("Juan", make_format(prefix="Sr. ", suffix="."))
    assert result.text == "Sr. Juan."


def test_render_uppercase(make_format):
    result = TextRenderer().render("juan", make_format(uppercase=True))
    assert result.text == "JUAN"


def test_render_none_returns_empty(make_format):
    result = TextRenderer().render(None, make_format())
    assert result.text == ""
