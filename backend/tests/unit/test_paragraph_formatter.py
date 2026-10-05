"""Unit tests for ParagraphFormatter (pure)."""
from apps.domain.rendering.paragraph_formatter import ParagraphFormatter


def test_apply_prefix_suffix(make_format):
    result = ParagraphFormatter().apply("Juan", make_format(prefix="Sr. ", suffix="."))
    assert result == "Sr. Juan."


def test_apply_uppercase(make_format):
    assert ParagraphFormatter().apply("juan", make_format(uppercase=True)) == "JUAN"


def test_apply_no_changes(make_format):
    assert ParagraphFormatter().apply("Juan", make_format()) == "Juan"


def test_apply_multiple(make_format):
    result = ParagraphFormatter().apply(
        "juan", make_format(prefix="[", suffix="]", uppercase=True)
    )
    assert result == "[JUAN]"
