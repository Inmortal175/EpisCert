"""Result of an Excel ingestion (US-01, RF-04)."""
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class EmailChange:
    """Correo de una persona existente sustituido por la carga (RN-04.12)."""

    source_row: int
    dni: str
    full_name: str
    previous: str
    new: str


@dataclass(frozen=True)
class IngestionReport:
    batch_id: Any
    total_rows: int
    ok_rows: int
    error_rows: int
    skipped_rows: int = 0
    errors_csv_url: str | None = None
    email_changes: tuple[EmailChange, ...] = ()
