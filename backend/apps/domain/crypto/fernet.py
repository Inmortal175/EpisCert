"""Cifrado simétrico autenticado con Fernet (ADR-021).

Utilidades **puras**: reciben la lista de claves, no leen Django. Así pueden
usarse desde `persistence` (modelo `EmailSettings`) e `infrastructure` sin
romper la regla de dependencias (ADR-013).
"""
from collections.abc import Iterable

from cryptography.fernet import Fernet, MultiFernet


def _as_bytes(key) -> bytes:
    return key.encode("utf-8") if isinstance(key, str) else key


def build_fernet(keys: Iterable) -> MultiFernet:
    """`MultiFernet` que cifra con la primera clave y descifra con cualquiera."""
    return MultiFernet([Fernet(_as_bytes(key)) for key in keys])


def encrypt(plaintext: str, keys: Iterable) -> str:
    return build_fernet(keys).encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt(ciphertext: str, keys: Iterable) -> str:
    return build_fernet(keys).decrypt(ciphertext.encode("utf-8")).decode("utf-8")
