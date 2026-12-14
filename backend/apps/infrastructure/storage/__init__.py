"""Storage adapters."""
from .filesystem import LocalFilesystemStorage
from .s3 import S3Storage

__all__ = ["LocalFilesystemStorage", "S3Storage"]
