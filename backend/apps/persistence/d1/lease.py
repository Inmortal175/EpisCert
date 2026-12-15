"""Bloqueo temporal por registro, en lugar de `SELECT ... FOR UPDATE` (ADR-029)."""

LEASE_SCHEMA = (
    "CREATE TABLE write_lease (key text PRIMARY KEY, owner text NOT NULL, expires_at real NOT NULL)",
    # Siempre vacía: insertar un 0 viola el CHECK y deshace el lote entero.
    "CREATE TABLE tx_guard (ok integer NOT NULL CONSTRAINT ck_tx_guard CHECK (ok = 1))",
)

ACQUIRE = (
    "INSERT INTO write_lease (key, owner, expires_at) VALUES (?, ?, ?) "
    "ON CONFLICT (key) DO UPDATE SET owner = excluded.owner, expires_at = excluded.expires_at "
    "WHERE write_lease.expires_at < ?"
)
GUARD = (
    "INSERT INTO tx_guard SELECT 0 WHERE NOT EXISTS "
    "(SELECT 1 FROM write_lease WHERE key = ? AND owner = ?)"
)
RELEASE = "DELETE FROM write_lease WHERE key = ? AND owner = ?"
