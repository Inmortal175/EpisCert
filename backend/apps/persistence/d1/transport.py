"""Cómo llega el SQL a la base (ADR-029): consultas sueltas y lotes atómicos, nada más."""
import json
import sqlite3
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True)
class Result:
    columns: list[str] = field(default_factory=list)
    rows: list[tuple] = field(default_factory=list)
    changes: int = -1
    lastrowid: int | None = None


class SqliteTransport:
    """Un archivo SQLite local que se comporta como D1 (desarrollo y pruebas)."""

    def __init__(self, path: str) -> None:
        self._connection = sqlite3.connect(
            path, isolation_level=None, check_same_thread=False, uri=True
        )
        self._connection.execute("PRAGMA foreign_keys = ON")

    def query(self, sql: str, params: list) -> Result:
        cursor = self._connection.execute(sql, params)
        columns = [column[0] for column in cursor.description or []]
        return Result(columns, cursor.fetchall(), cursor.rowcount, cursor.lastrowid)

    def batch(self, statements: list[tuple[str, list]]) -> None:
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            for sql, params in statements:
                self._connection.execute(sql, params)
            self._connection.execute("COMMIT")
        except BaseException:
            if self._connection.in_transaction:
                self._connection.execute("ROLLBACK")
            raise

    def close(self) -> None:
        self._connection.close()


class HttpTransport:
    """La pasarela del Worker (`deploy/cloudflare/d1-gateway`), que es quien toca D1.

    Si la red falla durante un lote no se sabe si llegó a aplicarse.
    """

    def __init__(self, url: str, *, timeout: float = 30) -> None:
        self._url = url.rstrip("/")
        self._timeout = timeout

    def query(self, sql: str, params: list) -> Result:
        read = sql.lstrip().upper().startswith(("SELECT", "WITH", "PRAGMA", "EXPLAIN"))
        data = self._post("/query", {"sql": sql, "params": params, "read": read})
        return Result(
            data.get("columns", []),
            [tuple(row) for row in data.get("rows", [])],
            data.get("changes", -1),
            data.get("lastRowId"),
        )

    def batch(self, statements: list[tuple[str, list]]) -> None:
        body = [{"sql": sql, "params": params} for sql, params in statements]
        self._post("/batch", {"statements": body})

    def _post(self, path: str, payload: dict) -> dict:
        request = urllib.request.Request(
            self._url + path,
            json.dumps(payload, default=_json_value).encode(),
            {"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                data = json.load(response)
        except (OSError, ValueError) as exc:
            raise sqlite3.OperationalError(f"d1_unreachable: {exc}") from exc
        if not data.get("ok"):
            error = data.get("error", "d1_error")
            # Restricciones y triggers: SQLite los informa como error de integridad.
            if "SQLITE_CONSTRAINT" in error:
                raise sqlite3.IntegrityError(error)
            raise sqlite3.OperationalError(error)
        return data

    def close(self) -> None:
        """Cada petición abre y cierra su conexión."""


def _json_value(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat(" ")
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"valor no enviable a D1: {type(value).__name__}")
