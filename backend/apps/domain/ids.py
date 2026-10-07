"""Generación de identificadores de dominio (ADR-018, RNF-38).

UUID v7: 48 bits de timestamp UNIX en milisegundos + 74 bits aleatorios
(RFC 9562). Es *time-ordered*, lo que mejora la localidad de índice en
PostgreSQL; el timestamp de alta resolución queda expuesto, riesgo bajo.

`uuid_utils.uuid7()` puede devolver un `uuid_utils.UUID` que no siempre es
subclase de `uuid.UUID`. Se normaliza a `uuid.UUID` de la stdlib vía `bytes`
para que el ORM y el resto del código trabajen con un único tipo.
"""
import uuid

import uuid_utils


def new_id() -> uuid.UUID:
    """Devuelve un UUID v7 (time-ordered) como `uuid.UUID` estándar."""
    generated = uuid_utils.uuid7()
    return uuid.UUID(bytes=generated.bytes)
