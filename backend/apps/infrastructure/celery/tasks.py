"""Celery tasks (ADR-026). Thin adapters over application services (ADR-013).

`issue_enrollment_batch` runs `IssuanceService.process_enrollment`. A Redis lock
per enrollment keeps a single run at a time (the row lock + re-check inside the
service is what guarantees correctness; this only avoids wasted work). Errors
of the environment are retried with exponential backoff (RN-09.16); the lock is
always released so a retry can run.
"""
import logging
import uuid

from celery import Task, shared_task
from django.conf import settings
from django.core.cache import cache
from django.db import InterfaceError, OperationalError

from apps.application.issuance import IssuanceService

logger = logging.getLogger(__name__)

LOCK_PREFIX = "issuance-lock:"
MAX_RETRIES = 3


class _IssuanceTask(Task):
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        # Retries exhausted (or a non-retryable error): the enrollment stays in
        # `issuing` and can be resumed from the UI (RN-09.15, RN-09.16).
        logger.error(
            "async issuance failed for enrollment %s after retries: %s",
            args[0] if args else "?",
            exc,
        )


@shared_task(
    base=_IssuanceTask,
    acks_late=True,
    autoretry_for=(OperationalError, InterfaceError, OSError),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True,
    max_retries=MAX_RETRIES,
)
def issue_enrollment_batch(enrollment_id: str) -> dict:
    lock_key = f"{LOCK_PREFIX}{enrollment_id}"
    token = uuid.uuid4().hex
    if not cache.add(lock_key, token, settings.ISSUANCE_TASK_MAX_SECONDS):
        logger.info("issuance of enrollment %s already running", enrollment_id)
        return {"status": "locked"}
    try:
        result = IssuanceService().process_enrollment(enrollment_id)
    finally:
        if cache.get(lock_key) == token:
            cache.delete(lock_key)
    return {
        "status": "done",
        "issued": result.issued,
        "errors": result.errors,
        "skipped": result.skipped,
    }
