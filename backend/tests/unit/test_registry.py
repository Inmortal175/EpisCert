"""Unit tests for the repository registry (pure)."""
import pytest

from apps.application import registry


def test_register_and_get_repository():
    registry.register_repository("unit_test_repo", "impl")
    try:
        assert registry.get_repository("unit_test_repo") == "impl"
    finally:
        registry._repositories.pop("unit_test_repo", None)


def test_get_unregistered_repository_raises_runtime_error():
    with pytest.raises(RuntimeError, match="not registered"):
        registry.get_repository("does_not_exist")


def test_reset_registry_clears(monkeypatch):
    monkeypatch.setattr(registry, "_repositories", {"tmp": "impl"})
    registry.reset_registry()
    assert registry._repositories == {}
