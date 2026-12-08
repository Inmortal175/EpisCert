from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Protocol, runtime_checkable


@runtime_checkable
class UnitOfWork(Protocol):
    def atomic(self) -> AbstractContextManager:
        """Return a context manager wrapping a database transaction."""
        ...

    def on_commit(self, callback: Callable[[], None]) -> None:
        """Run `callback` once the current transaction commits (now if none)."""
        ...
