"""Normalización de texto (RN-03.9, RN-07.6)."""
import unicodedata


def nfc(value: str) -> str:
    """Une cada letra con su tilde combinante: las fuentes PDF no dibujan la forma NFD."""
    return unicodedata.normalize("NFC", value)
