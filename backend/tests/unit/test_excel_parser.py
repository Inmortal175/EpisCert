"""Unit tests for the XLSX parser (pure, no database)."""
from io import BytesIO

from openpyxl import Workbook

from apps.application.excel_ingestion.parser import is_valid_xlsx, read_rows


def _make_xlsx(headers, rows) -> bytes:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(headers)
    for row in rows:
        worksheet.append(row)
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def test_is_valid_xlsx_accepts_valid_magic_bytes():
    assert is_valid_xlsx(b"PK\x03\x04rest")
    assert is_valid_xlsx(b"PK\x05\x06rest")


def test_is_valid_xlsx_rejects_invalid_magic_bytes():
    assert not is_valid_xlsx(b"%PDF-1.4")
    assert not is_valid_xlsx(b"not an xlsx")


def test_read_rows_skips_header():
    data = _make_xlsx(["A", "B"], [[1, 2], [3, 4]])
    assert read_rows(data) == [(1, 2), (3, 4)]


def test_read_rows_reads_formulas_as_values_or_none():
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(["A"])
    worksheet.append(["=1+1"])
    buffer = BytesIO()
    workbook.save(buffer)

    rows = read_rows(buffer.getvalue())
    assert rows == [(None,)]
