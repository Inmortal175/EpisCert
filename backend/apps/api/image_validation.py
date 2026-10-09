"""Image asset helpers (RF-06, T-096/T-098).

Detects real image type from magic bytes so a renamed file (e.g. an SVG or
an executable with a `.png` extension) is rejected. Domain-pure: no Django.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ImageType:
    mime: str
    extension: str


_PNG = ImageType("image/png", ".png")
_JPEG = ImageType("image/jpeg", ".jpg")
_GIF = ImageType("image/gif", ".gif")
_WEBP = ImageType("image/webp", ".webp")

_MAX_BYTES = 5 * 1024 * 1024  # 5 MB


def detect_image_type(data: bytes) -> ImageType | None:
    """Return the detected image type from magic bytes or None."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return _PNG
    if data.startswith(b"\xff\xd8\xff"):
        return _JPEG
    if data.startswith((b"GIF87a", b"GIF89a")):
        return _GIF
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return _WEBP
    return None


def is_within_size_limit(data: bytes) -> bool:
    return len(data) <= _MAX_BYTES
