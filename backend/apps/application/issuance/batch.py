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


@dataclass(frozen=True)
class IssueOutcome:
    """Result of `request_issue` (RN-09.12).

    `mode == "sync"`: `batch` has the result. `mode == "async"`: the batch was
    handed to the worker; `total` is the number of pending rows at that time.
    """

    mode: str
    enrollment_id: Any
    batch: BatchResult | None = None
    total: int = 0
