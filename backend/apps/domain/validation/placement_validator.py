"""Pure validator for FieldPlacement / ImagePlacement (INV-03, INV-09).

Reads attributes only (duck typing), so it works both with Django models
and with plain objects in unit tests. No Django imports (ADR-013).
"""
from decimal import Decimal
from typing import Any, Protocol, runtime_checkable

from apps.domain.exceptions import DomainError


@runtime_checkable
class _Placeable(Protocol):
    x_ratio: Any
    y_ratio: Any
    w_ratio: Any
    h_ratio: Any
    field_definition: Any
    template_version: Any


class PlacementValidator:
    """Validate placement geometry (INV-03) and type coherence (INV-09)."""

    def bounds_error(self, placement: _Placeable) -> str | None:
        """Return the bounds violation code, or None if valid."""
        x = self._to_decimal(placement.x_ratio)
        y = self._to_decimal(placement.y_ratio)
        w = self._to_decimal(placement.w_ratio)
        h = self._to_decimal(placement.h_ratio)

        for value in (x, y):
            if value is not None and (value < 0 or value > 1):
                return "ratio_out_of_bounds"
        for value in (w, h):
            if value is not None and (value <= 0 or value > 1):
                return "ratio_out_of_bounds"

        if x is not None and w is not None and x + w > 1:
            return "placement_exceeds_canvas"
        if y is not None and h is not None and y + h > 1:
            return "placement_exceeds_canvas"
        return None

    def validate_bounds(self, placement: _Placeable) -> None:
        """Raise DomainError if the placement ratios are invalid (INV-03)."""
        error = self.bounds_error(placement)
        if error is not None:
            raise DomainError(error)

    def coherence_error(self, placement: _Placeable) -> str | None:
        """Return the coherence violation code, or None if coherent (INV-09)."""
        field_definition = getattr(placement, "field_definition", None)
        template_version = getattr(placement, "template_version", None)
        if field_definition is None or template_version is None:
            return None
        if (
            field_definition.certificate_type_id
            != template_version.template.certificate_type_id
        ):
            return "field_definition_wrong_type"
        return None

    def validate_coherence(self, placement: _Placeable) -> None:
        """Raise DomainError if the field and template types differ (INV-09)."""
        error = self.coherence_error(placement)
        if error is not None:
            raise DomainError(error)

    @staticmethod
    def _to_decimal(value: Any) -> Decimal | None:
        if value is None:
            return None
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))
