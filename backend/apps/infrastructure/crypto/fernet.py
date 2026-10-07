"""Adaptador de cifrado que lee las claves de la configuración de Django."""
from django.conf import settings

from apps.domain.crypto import fernet as _fernet


def get_fernet():
    """`MultiFernet` construido desde `settings.FERNET_KEYS` (ADR-021)."""
    return _fernet.build_fernet(settings.FERNET_KEYS)


def encrypt(plaintext: str) -> str:
    return _fernet.encrypt(plaintext, settings.FERNET_KEYS)


def decrypt(ciphertext: str) -> str:
    return _fernet.decrypt(ciphertext, settings.FERNET_KEYS)
