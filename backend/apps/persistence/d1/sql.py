"""Lectura superficial del SQL que genera Django (ADR-029)."""
import re
from decimal import Decimal

MAX_PARAMETERS = 100  # límite de D1 por consulta

_PLACEHOLDER = re.compile(r"(?<!%)%s")
_WRITTEN_TABLE = re.compile(
    r'^\s*(?:INSERT(?:\s+OR\s+\w+)?\s+INTO|REPLACE\s+INTO|UPDATE|DELETE\s+FROM)\s+"?(\w+)"?',
    re.IGNORECASE,
)
_READ_TABLE = re.compile(r'\b(?:FROM|JOIN)\s+"?(\w+)"?', re.IGNORECASE)


def written_table(sql: str) -> str | None:
    match = _WRITTEN_TABLE.match(sql)
    return match.group(1) if match else None


def read_tables(sql: str) -> set[str]:
    return set(_READ_TABLE.findall(sql))


def literal(value) -> str:
    """El valor como literal de SQLite."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, bytes | bytearray | memoryview):
        return f"X'{bytes(value).hex()}'"
    text = str(value) if isinstance(value, str | Decimal) else None
    if text is None or "\x00" in text:
        raise ValueError(f"valor no representable en SQL: {type(value).__name__}")
    quoted = text.replace("'", "''")
    return f"'{quoted}'"


def bind(sql: str, params) -> tuple[str, list]:
    """Pasa de `%s` a `?`; con más de 100 valores los escribe dentro del SQL."""
    if params is None:
        return sql, []
    if len(params) > MAX_PARAMETERS:
        return sql % tuple(literal(value) for value in params), []
    return _PLACEHOLDER.sub("?", sql).replace("%%", "%"), list(params)
