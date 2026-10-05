from typing import Any

from apps.domain.exceptions import DomainError

from .renderers import DateRenderer, FieldRenderer, NumberRenderer, TextRenderer


class RendererRegistry:
    """Pick the first FieldRenderer that supports a field definition."""

    def __init__(self, renderers: list[FieldRenderer] | None = None) -> None:
        self._renderers: list[FieldRenderer] = (
            list(renderers)
            if renderers is not None
            else [TextRenderer(), DateRenderer(), NumberRenderer()]
        )

    def register(self, renderer: FieldRenderer) -> None:
        self._renderers.append(renderer)

    def get_for(self, field_definition: Any) -> FieldRenderer:
        for renderer in self._renderers:
            if renderer.supports(field_definition):
                return renderer
        raise DomainError("no_renderer_for_field")
