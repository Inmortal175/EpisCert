"""Unit tests for RendererRegistry (pure)."""
from types import SimpleNamespace

import pytest

from apps.domain.exceptions import DomainError
from apps.domain.rendering.renderer_registry import RendererRegistry
from apps.domain.rendering.renderers import DateRenderer, TextRenderer


def _field(data_type):
    return SimpleNamespace(data_type=data_type)


def test_get_for_text():
    assert isinstance(RendererRegistry().get_for(_field("text")), TextRenderer)


def test_get_for_date():
    assert isinstance(RendererRegistry().get_for(_field("date")), DateRenderer)


def test_get_for_unknown_raises():
    with pytest.raises(DomainError, match="no_renderer_for_field"):
        RendererRegistry().get_for(_field("unknown"))


def test_register_adds_renderer_and_get_for_returns_it():
    class AlwaysRenderer:
        def supports(self, field_definition):
            return True

        def render(self, value, paragraph_format):  # pragma: no cover - unused
            raise NotImplementedError

    registry = RendererRegistry(renderers=[])
    renderer = AlwaysRenderer()
    registry.register(renderer)
    assert registry.get_for(_field("anything")) is renderer
