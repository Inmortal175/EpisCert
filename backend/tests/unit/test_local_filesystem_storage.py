"""Unit tests for LocalFilesystemStorage (ADR-006, RNF-34)."""
import pytest

from apps.domain.exceptions import DomainError
from apps.domain.storage import StorageAdapter
from apps.infrastructure.storage.filesystem import LocalFilesystemStorage


def test_save_and_get_roundtrip(tmp_path):
    storage = LocalFilesystemStorage(tmp_path)
    uri = storage.save(b"data", "certificates/x.pdf")
    assert uri.startswith("file://")
    assert storage.get(uri) == b"data"


def test_exists_and_delete(tmp_path):
    storage = LocalFilesystemStorage(tmp_path)
    uri = storage.save(b"data", "assets/logo.png")
    assert storage.exists(uri)
    storage.delete(uri)
    assert not storage.exists(uri)


@pytest.mark.parametrize("key", ["../evil.txt", "/etc/passwd", "a/../../evil"])
def test_rejects_path_traversal(tmp_path, key):
    storage = LocalFilesystemStorage(tmp_path)
    with pytest.raises(DomainError, match="invalid_storage_key"):
        storage.save(b"x", key)


def test_rejects_non_file_uri(tmp_path):
    storage = LocalFilesystemStorage(tmp_path)
    with pytest.raises(DomainError, match="invalid_storage_uri"):
        storage.get("s3://bucket/key")


def test_conforms_to_storage_adapter(tmp_path):
    assert isinstance(LocalFilesystemStorage(tmp_path), StorageAdapter)


def test_default_root_reads_settings(settings, tmp_path):
    settings.STORAGE_ROOT = str(tmp_path)
    storage = LocalFilesystemStorage()
    uri = storage.save(b"x", "a.bin")
    assert storage.get(uri) == b"x"


def test_delete_missing_is_noop(tmp_path):
    storage = LocalFilesystemStorage(tmp_path)
    storage.delete(f"file://{tmp_path}/does-not-exist.pdf")
