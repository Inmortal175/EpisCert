"""Conexión DB-API que difiere las escrituras de una transacción (ADR-029)."""
import sqlite3
import time
import uuid

from .errors import PendingReadError, UnsupportedInTransactionError
from .lease import ACQUIRE, GUARD, RELEASE
from .sql import bind, read_tables, written_table
from .transport import Result

_READ_VERBS = ("SELECT", "WITH", "PRAGMA", "EXPLAIN")


class D1Connection:
    def __init__(
        self, transport, *, immediate_tables: frozenset[str], lease_ttl: float, lease_wait: float
    ) -> None:
        self.transport = transport
        self.in_transaction = False
        self._immediate_tables = immediate_tables
        self._lease_ttl = lease_ttl
        self._lease_wait = lease_wait
        self._reset()

    def _reset(self) -> None:
        self._pending: list[tuple[str, list, str]] = []
        self._marks: dict[str, int] = {}
        self._leases: list[str] = []
        self._owner = uuid.uuid4().hex

    def cursor(self) -> "D1Cursor":
        return D1Cursor(self)

    # --- Ejecución -------------------------------------------------------------------------

    def run(self, sql: str, params: list) -> tuple[Result, bool]:
        """Devuelve el resultado y si la sentencia quedó pendiente."""
        if not self.in_transaction:
            return self.transport.query(sql, params), False
        table = written_table(sql)
        if table is None:
            if not sql.lstrip().upper().startswith(_READ_VERBS):
                raise UnsupportedInTransactionError(f"sentencia no admitida: {sql[:60]}")
            stale = read_tables(sql) & {name for _, _, name in self._pending}
            if stale:
                raise PendingReadError(f"lectura de {sorted(stale)} con escrituras pendientes")
        elif table not in self._immediate_tables:
            if " RETURNING " in sql.upper():
                raise UnsupportedInTransactionError("RETURNING dentro de una transacción")
            self._pending.append((sql, params, table))
            # El número real se conoce al confirmar; Django solo necesita que no sea 0.
            return Result(changes=1), True
        return self.transport.query(sql, params), False

    # --- Transacción -----------------------------------------------------------------------

    def commit(self) -> None:
        writes = [(sql, params) for sql, params, _ in self._pending]
        held = [[key, self._owner] for key in self._leases]
        if writes:
            guards = [(GUARD, params) for params in held]
            releases = [(RELEASE, params) for params in held]
            try:
                self.transport.batch(guards + writes + releases)
            except sqlite3.IntegrityError as exc:
                if "ck_tx_guard" in str(exc):
                    raise sqlite3.OperationalError("lease_lost") from exc
                raise
        else:
            self._release()
        self._reset()

    def rollback(self) -> None:
        self._release()
        self._reset()

    def savepoint(self, sid: str) -> None:
        self._marks[sid] = len(self._pending)

    def savepoint_commit(self, sid: str) -> None:
        self._marks.pop(sid, None)

    def savepoint_rollback(self, sid: str) -> None:
        if sid in self._marks:
            del self._pending[self._marks[sid] :]

    # --- Bloqueos --------------------------------------------------------------------------

    def acquire(self, key: str) -> None:
        if not self.in_transaction:
            raise UnsupportedInTransactionError("un bloqueo solo se toma dentro de una transacción")
        if key in self._leases:
            return
        deadline = time.monotonic() + self._lease_wait
        while True:
            now = time.time()
            params = [key, self._owner, now + self._lease_ttl, now]
            if self.transport.query(ACQUIRE, params).changes == 1:
                self._leases.append(key)
                return
            if time.monotonic() >= deadline:
                raise sqlite3.OperationalError(f"lease_busy: {key}")
            time.sleep(0.05)

    def _release(self) -> None:
        for key in self._leases:
            self.transport.query(RELEASE, [key, self._owner])

    def close(self) -> None:
        self.transport.close()


class D1Cursor:
    arraysize = 1

    def __init__(self, connection: D1Connection) -> None:
        self._connection = connection
        self._rows: list[tuple] = []
        self._position = 0
        self._lastrowid: int | None = None
        self._deferred = False
        self.rowcount = -1
        self.description = None

    def execute(self, sql, params=None):
        sql, params = bind(sql, params)
        result, self._deferred = self._connection.run(sql, params)
        self._rows, self._position = result.rows, 0
        self.rowcount = result.changes
        self._lastrowid = result.lastrowid
        self.description = [(name, *[None] * 6) for name in result.columns] or None
        return self

    def executemany(self, sql, param_list):
        for params in param_list:
            self.execute(sql, params)
        return self

    @property
    def lastrowid(self):
        if self._deferred:
            raise UnsupportedInTransactionError(
                "no hay ID autonumérico para una inserción pendiente; use un ID generado en Python"
            )
        return self._lastrowid

    def fetchone(self):
        rows = self.fetchmany(1)
        return rows[0] if rows else None

    def fetchmany(self, size=None):
        start = self._position
        self._position += size or self.arraysize
        return self._rows[start : self._position]

    def fetchall(self):
        return self.fetchmany(len(self._rows) - self._position) if self._rows else []

    def __iter__(self):
        return iter(self.fetchall())

    def close(self):
        self._rows = []
