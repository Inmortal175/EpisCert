"""Selección del almacenamiento por configuración (ADR-006): disco en desarrollo, S3/R2 en producción."""
from types import SimpleNamespace

import pytest

from apps.infrastructure.storage import LocalFilesystemStorage, S3Storage
from apps.infrastructure.storage.factory import StorageConfigError, build_storage


def _config(**overrides):
    base = {
        "STORAGE_BACKEND": "filesystem",
        "STORAGE_ROOT": "/tmp/x",
        "S3_BUCKET": "",
        "S3_ENDPOINT_URL": "",
        "S3_ACCESS_KEY_ID": "",
        "S3_SECRET_ACCESS_KEY": "",
        "S3_REGION": "auto",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_filesystem_is_the_default():
    assert isinstance(build_storage(_config()), LocalFilesystemStorage)


def test_s3_backend_builds_an_s3_storage_with_the_bucket():
    storage = build_storage(
        _config(
            STORAGE_BACKEND="s3",
            S3_BUCKET="certs",
            S3_ENDPOINT_URL="https://cuenta.r2.cloudflarestorage.com",
            S3_ACCESS_KEY_ID="id",
            S3_SECRET_ACCESS_KEY="secreto",
        )
    )
    assert isinstance(storage, S3Storage)
    assert storage.save.__self__._bucket == "certs"


@pytest.mark.parametrize("missing", ["S3_BUCKET", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY"])
def test_s3_backend_without_required_settings_fails_at_startup(missing):
    values = {
        "STORAGE_BACKEND": "s3",
        "S3_BUCKET": "certs",
        "S3_ACCESS_KEY_ID": "id",
        "S3_SECRET_ACCESS_KEY": "secreto",
        missing: "",
    }
    with pytest.raises(StorageConfigError) as exc:
        build_storage(_config(**values))
    assert missing in str(exc.value)


def test_an_unknown_backend_is_rejected():
    with pytest.raises(StorageConfigError):
        build_storage(_config(STORAGE_BACKEND="ftp"))
