"""Service locator for repository implementations.

`apps.application` must not import Django or `apps.persistence` (ADR-013).
`apps.persistence` registers its concrete adapters here at startup
(`PersistenceConfig.ready()`), so application services can be built with
no arguments (e.g. in tests) while resolving a default repository.
"""
from typing import Any

_repositories: dict[str, Any] = {}


def register_repository(name: str, repository: Any) -> None:
    """Register (or replace) a repository implementation under `name`."""
    _repositories[name] = repository


def get_repository(name: str) -> Any:
    """Return the repository registered under `name` or raise RuntimeError."""
    try:
        return _repositories[name]
    except KeyError as exc:
        raise RuntimeError(f"repository not registered: {name}") from exc


def reset_registry() -> None:
    """Clear the registry (tests only)."""
    _repositories.clear()
