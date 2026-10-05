"""Result of a batch issuance (RF-09)."""
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class BatchResult:
    enrollment_id: Any
    issued: int
    errors: int
    skipped: int
    error_details: list = field(default_factory=list)
