"""Unit tests for DateRenderer (pure)."""
import pytest

from apps.domain.exceptions import DomainError
from apps.domain.rendering.renderers.date import DateRenderer


def test_render_default_format(make_format):
    result = DateRenderer().render("2025-06-15", make_format(date_format="dd/MM/yyyy"))
    assert result.text == "15/06/2025"


def test_render_custom_format(make_format):
    result = DateRenderer().render("2025-06-15", make_format(date_format="yyyy-MM-dd"))
    assert result.text == "2025-06-15"


def test_render_none_returns_empty(make_format):
    assert DateRenderer().render(None, make_format()).text == ""


def test_render_invalid_date_raises(make_format):
    with pytest.raises(DomainError, match="invalid_date"):
        DateRenderer().render("not-a-date", make_format())


def test_render_datetime_value(make_format):
    from datetime import datetime

    result = DateRenderer().render(
        datetime(2025, 6, 15, 10, 30), make_format(date_format="dd/MM/yyyy")
    )
    assert result.text == "15/06/2025"
