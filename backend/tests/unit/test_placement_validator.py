"""Unit tests for PlacementValidator (pure, no database)."""
from decimal import Decimal
from types import SimpleNamespace

import pytest

from apps.domain.exceptions import DomainError
from apps.domain.validation import PlacementValidator


def _placement(**overrides):
    values = {"x_ratio": 0.1, "y_ratio": 0.2, "w_ratio": 0.4, "h_ratio": 0.05}
    values.update(overrides)
    return SimpleNamespace(**values)


def test_validate_bounds_accepts_valid_ratios():
    PlacementValidator().validate_bounds(_placement())


@pytest.mark.parametrize(
    "field,value",
    [
        ("x_ratio", -0.01),
        ("x_ratio", 1.01),
        ("y_ratio", -0.50),
        ("w_ratio", 2.00),
        ("h_ratio", -1.00),
    ],
)
def test_validate_bounds_rejects_out_of_range(field, value):
    with pytest.raises(DomainError, match="ratio_out_of_bounds"):
        PlacementValidator().validate_bounds(_placement(**{field: value}))


@pytest.mark.parametrize("x,w", [(0.80, 0.30), (0.99, 0.02), (0.50, 0.51)])
def test_validate_bounds_rejects_exceeds_canvas(x, w):
    with pytest.raises(DomainError, match="placement_exceeds_canvas"):
        PlacementValidator().validate_bounds(_placement(x_ratio=x, w_ratio=w))


def test_validate_coherence_accepts_same_certificate_type():
    placement = SimpleNamespace(
        field_definition=SimpleNamespace(certificate_type_id="type-1"),
        template_version=SimpleNamespace(
            template=SimpleNamespace(certificate_type_id="type-1")
        ),
    )
    PlacementValidator().validate_coherence(placement)


def test_validate_coherence_rejects_different_certificate_type():
    placement = SimpleNamespace(
        field_definition=SimpleNamespace(certificate_type_id="type-1"),
        template_version=SimpleNamespace(
            template=SimpleNamespace(certificate_type_id="type-2")
        ),
    )
    with pytest.raises(DomainError, match="field_definition_wrong_type"):
        PlacementValidator().validate_coherence(placement)


def test_bounds_error_returns_code_not_raises():
    validator = PlacementValidator()
    assert validator.bounds_error(_placement()) is None
    assert validator.bounds_error(_placement(x_ratio=-1)) == "ratio_out_of_bounds"
    assert (
        validator.bounds_error(_placement(x_ratio=0.8, w_ratio=0.3))
        == "placement_exceeds_canvas"
    )


def test_to_decimal_handles_float_and_decimal():
    validator = PlacementValidator()
    assert validator._to_decimal(0.1) == Decimal("0.1")
    assert validator._to_decimal(Decimal("0.5")) == Decimal("0.5")
    assert validator._to_decimal(None) is None
