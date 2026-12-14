"""Almacenamiento S3 compatible (Cloudflare R2, AWS S3, MinIO) sin disco local (ADR-006, RNF-14)."""
import logging
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from apps.domain.exceptions import DomainError

logger = logging.getLogger(__name__)

URI_PREFIX = "s3://"
_MISSING_CODES = {"404", "NoSuchKey", "NotFound"}


class S3Storage:
    """Guarda objetos en un bucket; la URI es `s3://{bucket}/{key}`.

    Un objeto inexistente se informa como `FileNotFoundError` (igual que el disco). Cualquier otra
    falla del servicio se eleva como `OSError` para que el worker reintente (RN-09.16).
    """

    def __init__(self, *, client: Any, bucket: str) -> None:
        self._client = client
        self._bucket = bucket

    def save(self, data: bytes, key: str) -> str:
        self._validate_key(key)
        self._call("put_object", Bucket=self._bucket, Key=key, Body=data)
        return f"{URI_PREFIX}{self._bucket}/{key}"

    def get(self, uri: str) -> bytes:
        key = self._key_from_uri(uri)
        try:
            response = self._client.get_object(Bucket=self._bucket, Key=key)
            return response["Body"].read()
        except ClientError as exc:
            if _code(exc) in _MISSING_CODES:
                raise FileNotFoundError(uri) from exc
            raise self._unavailable(exc) from exc
        except BotoCoreError as exc:
            raise self._unavailable(exc) from exc

    def delete(self, uri: str) -> None:
        self._call("delete_object", Bucket=self._bucket, Key=self._key_from_uri(uri))

    def exists(self, uri: str) -> bool:
        key = self._key_from_uri(uri)
        try:
            self._client.head_object(Bucket=self._bucket, Key=key)
            return True
        except ClientError as exc:
            if _code(exc) in _MISSING_CODES:
                return False
            raise self._unavailable(exc) from exc
        except BotoCoreError as exc:
            raise self._unavailable(exc) from exc

    def _call(self, operation: str, **kwargs: Any) -> Any:
        try:
            return getattr(self._client, operation)(**kwargs)
        except (ClientError, BotoCoreError) as exc:
            raise self._unavailable(exc) from exc

    @staticmethod
    def _unavailable(exc: Exception) -> OSError:
        logger.error("Falla del almacenamiento S3: %s", type(exc).__name__)
        return OSError(f"almacenamiento no disponible ({type(exc).__name__})")

    @staticmethod
    def _validate_key(key: str) -> None:
        parts = key.replace("\\", "/").split("/")
        if not key or key.startswith(("/", "\\")) or ".." in parts:
            raise DomainError("invalid_storage_key")

    def _key_from_uri(self, uri: str) -> str:
        prefix = f"{URI_PREFIX}{self._bucket}/"
        if not uri.startswith(prefix) or len(uri) == len(prefix):
            raise DomainError("invalid_storage_uri")
        return uri[len(prefix) :]


def _code(exc: ClientError) -> str:
    return str(exc.response.get("Error", {}).get("Code", ""))
