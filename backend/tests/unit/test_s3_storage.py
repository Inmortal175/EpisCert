"""Almacenamiento S3/R2 para despliegue sin disco (ADR-006, RNF-14, RNF-34).

Cliente en memoria con la misma interfaz que boto3 (put/get/head/delete_object): no toca la red.
"""
import io

import pytest
from botocore.exceptions import ClientError

from apps.domain.exceptions import DomainError
from apps.infrastructure.storage.s3 import S3Storage


class FakeS3:
    """Cliente S3 mínimo en memoria."""

    def __init__(self):
        self.objects: dict[tuple[str, str], bytes] = {}
        self.fail_with: str | None = None

    def _maybe_fail(self, op):
        if self.fail_with:
            raise ClientError({"Error": {"Code": self.fail_with, "Message": "x"}}, op)

    def put_object(self, *, Bucket, Key, Body, ContentType=None, **_):
        self._maybe_fail("PutObject")
        self.objects[(Bucket, Key)] = Body

    def get_object(self, *, Bucket, Key):
        self._maybe_fail("GetObject")
        if (Bucket, Key) not in self.objects:
            raise ClientError({"Error": {"Code": "NoSuchKey", "Message": "x"}}, "GetObject")
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)])}

    def head_object(self, *, Bucket, Key):
        self._maybe_fail("HeadObject")
        if (Bucket, Key) not in self.objects:
            raise ClientError({"Error": {"Code": "404", "Message": "x"}}, "HeadObject")
        return {}

    def delete_object(self, *, Bucket, Key):
        self._maybe_fail("DeleteObject")
        self.objects.pop((Bucket, Key), None)


@pytest.fixture
def client():
    return FakeS3()


@pytest.fixture
def storage(client):
    return S3Storage(client=client, bucket="certs")


def test_save_returns_an_s3_uri_and_stores_the_bytes(storage, client):
    uri = storage.save(b"%PDF-1.7 hola", "certificates/abc.pdf")
    assert uri == "s3://certs/certificates/abc.pdf"
    assert client.objects[("certs", "certificates/abc.pdf")] == b"%PDF-1.7 hola"


def test_get_returns_what_was_saved(storage):
    uri = storage.save(b"datos", "a/b.bin")
    assert storage.get(uri) == b"datos"


def test_get_of_a_missing_object_raises_file_not_found_like_the_filesystem(storage):
    with pytest.raises(FileNotFoundError):
        storage.get("s3://certs/no/existe.pdf")


def test_exists_is_true_only_for_stored_objects(storage):
    uri = storage.save(b"x", "k.bin")
    assert storage.exists(uri) is True
    assert storage.exists("s3://certs/otro.bin") is False


def test_delete_removes_the_object_and_is_idempotent(storage):
    uri = storage.save(b"x", "k.bin")
    storage.delete(uri)
    storage.delete(uri)
    assert storage.exists(uri) is False


@pytest.mark.parametrize("key", ["", "/abs.pdf", "\\abs.pdf", "../fuera.pdf", "a/../../b.pdf"])
def test_unsafe_keys_are_rejected(storage, key):
    with pytest.raises(DomainError) as exc:
        storage.save(b"x", key)
    assert exc.value.code == "invalid_storage_key"


@pytest.mark.parametrize(
    "uri", ["file:///tmp/x.pdf", "s3://otro-bucket/x.pdf", "s3://certs", "https://certs/x.pdf", ""]
)
def test_foreign_uris_are_rejected(storage, uri):
    with pytest.raises(DomainError) as exc:
        storage.get(uri)
    assert exc.value.code == "invalid_storage_uri"


@pytest.mark.parametrize("operation", ["save", "get", "exists", "delete"])
def test_service_failures_surface_as_os_errors_so_the_worker_retries(storage, client, operation):
    uri = storage.save(b"x", "k.bin")
    client.fail_with = "InternalError"
    call = {
        "save": lambda: storage.save(b"y", "k2.bin"),
        "get": lambda: storage.get(uri),
        "exists": lambda: storage.exists(uri),
        "delete": lambda: storage.delete(uri),
    }[operation]
    with pytest.raises(OSError):
        call()
