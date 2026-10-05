"""Opaque QR image generator (INV-07, RF-10).

Pure module: no Django. Output is deterministic (same payload -> same PNG
bytes) so it does not break RNF-03.
"""
import io

import qrcode
from qrcode.constants import ERROR_CORRECT_M

from apps.domain.exceptions import DomainError


class QrGenerator:
    """Generate a QR PNG that encodes `payload` (e.g. the verification URL)."""

    def __init__(
        self,
        error_correction: int = ERROR_CORRECT_M,
        box_size: int = 10,
        border: int = 4,
    ) -> None:
        self._error_correction = error_correction
        self._box_size = box_size
        self._border = border

    def generate(self, payload: str) -> bytes:
        if not payload:
            raise DomainError("empty_qr_payload")

        qr = qrcode.QRCode(
            error_correction=self._error_correction,
            box_size=self._box_size,
            border=self._border,
        )
        qr.add_data(payload)
        qr.make(fit=True)
        image = qr.make_image(fill_color="black", back_color="white")

        buffer = io.BytesIO()
        image.save(buffer, format="PNG", optimize=False)
        return buffer.getvalue()
