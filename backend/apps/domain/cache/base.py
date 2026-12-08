from collections.abc import Callable
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class VerificationCache(Protocol):
    """Cache of public verification lookups (RN-11.11, RN-12.7, ADR-026).

    `kind` separates namespaces ("dni", "token"); `value` is the lookup input.
    Implementations never store `value` in clear and never raise: on failure
    they call `loader` directly (RN-11.14).
    """

    def get_or_load(
        self,
        kind: str,
        value: str,
        loader: Callable[[], Any],
        is_negative: Callable[[Any], bool] | None = None,
    ) -> Any:
        """Return the cached payload, or call `loader` and cache its result.

        The cache generation is read before `loader` runs and the result is
        stored under that same generation, so a concurrent invalidation can
        never publish pre-commit data under the new generation (RN-11.12).
        Results for which `is_negative` is true use the short TTL.
        """
        ...

    def invalidate_all(self) -> None:
        """Start a new generation: previous entries become unreachable."""
        ...


class NullVerificationCache:
    """No-op cache used when no adapter is registered."""

    def get_or_load(
        self,
        kind: str,
        value: str,
        loader: Callable[[], Any],
        is_negative: Callable[[Any], bool] | None = None,
    ) -> Any:
        return loader()

    def invalidate_all(self) -> None:
        return None
