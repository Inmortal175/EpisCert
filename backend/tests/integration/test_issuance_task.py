"""Celery task and queue adapter for async issuance (RF-09, RN-09.12..RN-09.16, ADR-026).

The task is a thin adapter over `IssuanceService.process_enrollment`: it adds a
per-enrollment lock (only one run at a time) and retries infrastructure errors
with exponential backoff. `acks_late` plus an explicit broker
`visibility_timeout` make redelivery safe and predictable.
"""
import uuid

import pytest
from celery.exceptions import Retry
from django.conf import settings
from django.core.cache import cache
from django.db import OperationalError

from apps.application.registry import get_repository
from apps.infrastructure.celery.queue import CeleryIssuanceQueue
from apps.infrastructure.celery.tasks import (
    LOCK_PREFIX,
    issue_enrollment_batch,
)
from apps.persistence.models import Certificate
from tests.integration.test_issuance_service_complete import _build_setup

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-09")]


@pytest.fixture
def data(storage_tmp):
    return _build_setup(with_qr=True)  # enrollment already `issuing`, 1 pending row


def test_task_when_run_processes_batch_and_returns_summary(data):
    result = issue_enrollment_batch.apply(args=[str(data["enrollment"].id)]).get()

    assert result["issued"] == 1
    assert result["errors"] == 0
    data["enrollment"].refresh_from_db()
    assert data["enrollment"].status == "issued"
    assert Certificate.objects.count() == 1


def test_task_when_run_releases_lock_afterwards(data):
    issue_enrollment_batch.apply(args=[str(data["enrollment"].id)]).get()

    assert cache.get(f"{LOCK_PREFIX}{data['enrollment'].id}") is None


def test_task_when_lock_is_held_does_not_process(data):
    cache.set(f"{LOCK_PREFIX}{data['enrollment'].id}", "other-run", 60)

    result = issue_enrollment_batch.apply(args=[str(data["enrollment"].id)]).get()

    assert result == {"status": "locked"}
    assert Certificate.objects.count() == 0
    # The lock of the other run is not released by this one.
    assert cache.get(f"{LOCK_PREFIX}{data['enrollment'].id}") == "other-run"


def test_task_when_infrastructure_fails_releases_lock_so_retry_can_run(
    data, monkeypatch
):
    from apps.application.issuance import IssuanceService

    def _boom(self, enrollment_id):
        raise OperationalError("db caída")

    monkeypatch.setattr(IssuanceService, "process_enrollment", _boom)

    # autoretry_for convierte el error en un reintento programado (Retry).
    with pytest.raises(Retry):
        issue_enrollment_batch.apply(
            args=[str(data["enrollment"].id)], throw=True
        ).get()

    assert cache.get(f"{LOCK_PREFIX}{data['enrollment'].id}") is None


def test_task_when_declared_retries_infrastructure_errors_with_backoff():
    assert issue_enrollment_batch.acks_late is True
    assert issue_enrollment_batch.max_retries == 3
    assert issue_enrollment_batch.retry_backoff is True
    assert OperationalError in issue_enrollment_batch.autoretry_for
    assert OSError in issue_enrollment_batch.autoretry_for


def test_broker_when_configured_has_explicit_visibility_timeout():
    options = settings.CELERY_BROKER_TRANSPORT_OPTIONS

    assert options["visibility_timeout"] >= 6 * 3600


def test_queue_adapter_when_enqueue_sends_task_with_string_id(monkeypatch):
    sent = []
    monkeypatch.setattr(
        issue_enrollment_batch,
        "apply_async",
        lambda *args, **kwargs: sent.append((args, kwargs)),
    )
    enrollment_id = uuid.uuid4()

    CeleryIssuanceQueue().enqueue(enrollment_id)

    assert sent == [((), {"args": [str(enrollment_id)]})]


def test_registry_when_started_exposes_queue_threshold_and_infrastructure_errors():
    assert isinstance(get_repository("issuance_queue"), CeleryIssuanceQueue)
    assert get_repository("issuance_async_threshold")() == settings.ISSUANCE_ASYNC_THRESHOLD
    assert OperationalError in get_repository("infrastructure_errors")
    assert OSError in get_repository("infrastructure_errors")
