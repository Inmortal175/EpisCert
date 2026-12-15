"""Bloqueo de un registro para motores sin `SELECT ... FOR UPDATE` (ADR-029).

En PostgreSQL no hace nada: allí bloquea `select_for_update()`.
"""
import uuid

from django.db import connections, router


def lock_row(model, key) -> None:
    connection = connections[router.db_for_write(model)]
    if not getattr(connection, "supports_leases", False):
        return
    try:
        key = uuid.UUID(str(key)).hex
    except ValueError:
        key = str(key)
    connection.acquire_lease(f"{model._meta.db_table}:{key}")
