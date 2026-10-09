"""Build a downloadable XLSX template for a certificate type (RF-04).

The header row uses the human-readable `label` of each `FieldDefinition`,
in the same order used by the ingestion mapping. Only the header row is
written: `read_rows()` discards exactly one header row, so any extra row
would be ingested as data.
"""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

HEADER_COLUMN_WIDTH = 22


def build_template(definitions: list) -> bytes:
    """Return XLSX bytes with one column per field definition."""
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Participantes"

    headers = [definition.label or definition.key for definition in definitions]
    worksheet.append(headers)
    for cell in worksheet[1]:
        cell.font = Font(bold=True)
    for index in range(1, len(headers) + 1):
        worksheet.column_dimensions[get_column_letter(index)].width = (
            HEADER_COLUMN_WIDTH
        )

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
