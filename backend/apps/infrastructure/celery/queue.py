"""Celery adapter of the `IssuanceQueue` port (ADR-026)."""
from typing import Any

from .tasks import issue_enrollment_batch


class CeleryIssuanceQueue:
    def enqueue(self, enrollment_id: Any) -> None:
        issue_enrollment_batch.apply_async(args=[str(enrollment_id)])
