from typing import Protocol, runtime_checkable


@runtime_checkable
class StorageAdapter(Protocol):
    def save(self, data: bytes, key: str) -> str:
        """Persist `data` under `key` and return its storage URI."""
        ...

    def get(self, uri: str) -> bytes:
        """Return the bytes stored at `uri`."""
        ...

    def delete(self, uri: str) -> None:
        """Delete the object at `uri` (no-op if missing)."""
        ...

    def exists(self, uri: str) -> bool:
        """Return True if an object exists at `uri`."""
        ...
