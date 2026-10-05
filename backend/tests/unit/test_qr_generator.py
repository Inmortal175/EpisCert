"""Unit tests for QrGenerator (pure)."""
from hashlib import sha256
from io import BytesIO

import pytest
from PIL import Image
from qrcode.constants import ERROR_CORRECT_M

from apps.domain.exceptions import DomainError
from apps.domain.qr.generator import QrGenerator

PAYLOAD = "https://dominio.com/verify/abc123"


def test_generate_returns_png_bytes():
    png = QrGenerator().generate(PAYLOAD)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_generate_is_deterministic():
    hashes = {sha256(QrGenerator().generate(PAYLOAD)).hexdigest() for _ in range(10)}
    assert len(hashes) == 1


def test_generate_different_payloads_different_images():
    first = QrGenerator().generate(PAYLOAD)
    second = QrGenerator().generate("https://dominio.com/verify/other")
    assert first != second


def test_generate_with_empty_payload_raises():
    with pytest.raises(DomainError, match="empty_qr_payload"):
        QrGenerator().generate("")


def test_generate_default_error_correction_is_medium():
    assert QrGenerator()._error_correction == ERROR_CORRECT_M


def test_generate_produces_reasonable_size():
    png = QrGenerator().generate(PAYLOAD)
    image = Image.open(BytesIO(png))
    assert image.size[0] >= 200
    assert image.size[1] >= 200
    assert len(png) >= 500
