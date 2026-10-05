"""Local filesystem storage adapter (ADR-006, RNF-14, RNF-34)."""
from pathlib import Path

from django.conf import settings

from apps.domain.exceptions import DomainError

FILE_PREFIX = "file://"


class LocalFilesystemStorage:
    """Store objects under a root directory, keyed by safe relative keys."""

    def __init__(self, root: Path | str | None = None) -> None:
        self._root = Path(root) if root is not None else None

    @property
    def root(self) -> Path:
        if self._root is not None:
            return self._root
        return Path(settings.STORAGE_ROOT)

    def save(self, data: bytes, key: str) -> str:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return f"{FILE_PREFIX}{path.as_posix()}"

    def get(self, uri: str) -> bytes:
        return self._path_from_uri(uri).read_bytes()

    def delete(self, uri: str) -> None:
        path = self._path_from_uri(uri)
        if path.exists():
            path.unlink()

    def exists(self, uri: str) -> bool:
        return self._path_from_uri(uri).exists()

    def _resolve(self, key: str) -> Path:
        parts = Path(key).parts
        if not key or key.startswith(("/", "\\")) or ".." in parts:
            raise DomainError("invalid_storage_key")
        root = self.root.resolve()
        path = (root / key).resolve()
        if path != root and root not in path.parents:
            raise DomainError("invalid_storage_key")
        return path

    @staticmethod
    def _path_from_uri(uri: str) -> Path:
        if not uri.startswith(FILE_PREFIX):
            raise DomainError("invalid_storage_uri")
        return Path(uri[len(FILE_PREFIX):])
