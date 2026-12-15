"""Usos que D1 no puede cumplir (ADR-029).

No heredan de las excepciones de `sqlite3` para que Django no las convierta en otras.
"""


class PendingReadError(Exception):
    """Se leyó una tabla con escrituras aún sin enviar: D1 devolvería datos viejos."""


class UnsupportedInTransactionError(Exception):
    """La operación necesita un resultado que un lote diferido no puede dar."""
