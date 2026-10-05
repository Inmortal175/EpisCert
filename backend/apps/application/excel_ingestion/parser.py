"""XLSX parsing helpers.

Only openpyxl (a pure library, not Django). Formulas are never executed:
`data_only=True` returns cached values, and formula cells without a cached
value are read as `None` (RNF-33, RN-04.5).
"""
from io import BytesIO
from typing import Any

from openpyxl import load_workbook

XLSX_MAGIC = (b"PK\x03\x04", b"PK\x05\x06")


def is_valid_xlsx(file_bytes: bytes) -> bool:
    """Return True if the bytes start with the XLSX (zip) magic bytes."""
    return file_bytes[:4] in XLSX_MAGIC


def read_rows(file_bytes: bytes) -> list[tuple[Any, ...]]:
    """Return the data rows (headers discarded) as tuples of raw values."""
    workbook = load_workbook(BytesIO(file_bytes), read_only=True, data_only=True)
    try:
        worksheet = workbook.active
        rows = worksheet.iter_rows(values_only=True)
        next(rows, None)  # discard the header row
        return [tuple(row) for row in rows]
    finally:
        workbook.close()
