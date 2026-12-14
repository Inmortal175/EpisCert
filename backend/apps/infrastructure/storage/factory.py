"""Construye el almacenamiento según la configuración (ADR-006)."""
from typing import Any

from .filesystem import LocalFilesystemStorage
from .s3 import S3Storage


class StorageConfigError(RuntimeError):
    """Configuración de almacenamiento incompleta o desconocida (falla al arrancar, no al usar)."""


def build_storage(config: Any) -> Any:
    backend = (config.STORAGE_BACKEND or "filesystem").lower()
    if backend == "filesystem":
        return LocalFilesystemStorage()
    if backend == "s3":
        missing = [
            name
            for name in ("S3_BUCKET", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY")
            if not getattr(config, name, "")
        ]
        if missing:
            raise StorageConfigError(f"Con STORAGE_BACKEND=s3 faltan: {', '.join(missing)}")
        import boto3  # noqa: PLC0415 - solo se necesita con este backend
        from botocore.config import Config  # noqa: PLC0415

        client = boto3.client(
            "s3",
            endpoint_url=config.S3_ENDPOINT_URL or None,
            aws_access_key_id=config.S3_ACCESS_KEY_ID,
            aws_secret_access_key=config.S3_SECRET_ACCESS_KEY,
            region_name=config.S3_REGION or "auto",
            config=Config(retries={"max_attempts": 3, "mode": "standard"}),
        )
        return S3Storage(client=client, bucket=config.S3_BUCKET)
    raise StorageConfigError(f"STORAGE_BACKEND desconocido: {backend!r} (use filesystem o s3)")
