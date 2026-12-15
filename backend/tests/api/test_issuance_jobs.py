"""Endpoint interno que consume la cola (RN-09.19..RN-09.21, T-290)."""
import uuid

import pytest
from django.core.cache import cache
from django.db import OperationalError

from apps.application.issuance import IssuanceService
from apps.application.registry import get_repository, register_repository
from apps.persistence.models import AuditLog, Certificate
from tests.integration.test_issuance_async import _add_participants
from tests.integration.test_issuance_service_complete import _build_setup

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-09")]

URL = "/api/v1/internal/issuance-jobs"
SECRET = "q" * 32


class FakeQueue:
    def __init__(self):
        self.enqueued = []

    def enqueue(self, enrollment_id):
        self.enqueued.append(str(enrollment_id))


@pytest.fixture
def queue(settings):
    settings.QUEUE_SECRET = SECRET
    settings.ISSUANCE_CHUNK_SIZE = 2
    original = get_repository("issuance_queue")
    fake = FakeQueue()
    register_repository("issuance_queue", fake)
    cache.clear()
    yield fake
    register_repository("issuance_queue", original)


@pytest.fixture
def enrollment(storage_tmp):
    data = _build_setup(with_qr=True)  # `issuing`, 1 pending row
    _add_participants(data["enrollment"], 2)
    return data["enrollment"]


def _post(client, enrollment_id, secret=SECRET):
    return client.post(
        URL,
        {"enrollment_id": str(enrollment_id)},
        content_type="application/json",
        HTTP_X_QUEUE_SECRET=secret,
    )


def test_job_with_wrong_secret_is_forbidden_and_issues_nothing(client, queue, enrollment):
    response = _post(client, enrollment.id, secret="x" * 32)

    assert response.status_code == 403
    assert response.json()["code"] == "queue_forbidden"
    assert Certificate.objects.count() == 0


def test_job_without_configured_secret_does_not_exist(client, settings, enrollment):
    settings.QUEUE_SECRET = ""

    assert _post(client, enrollment.id, secret="").status_code == 404


def test_job_issues_one_chunk_and_publishes_the_next(client, queue, enrollment):
    response = _post(client, enrollment.id)

    assert response.status_code == 200
    assert response.json()["status"] == "pending"
    assert response.json()["remaining"] == 1
    assert Certificate.objects.count() == 2
    assert queue.enqueued == [str(enrollment.id)]


def test_job_last_chunk_closes_enrollment_and_audits_batch_totals(client, queue, enrollment):
    _post(client, enrollment.id)

    response = _post(client, enrollment.id)

    assert response.json()["status"] == "done"
    enrollment.refresh_from_db()
    assert enrollment.status == "issued"
    assert len(queue.enqueued) == 1
    audit = AuditLog.objects.get(action="enrollment_issued")
    assert audit.metadata["issued"] == 3


def test_job_delivered_twice_after_finishing_does_not_duplicate(client, queue, enrollment):
    _post(client, enrollment.id)
    _post(client, enrollment.id)

    response = _post(client, enrollment.id)

    assert response.json()["status"] == "done"
    assert Certificate.objects.count() == 3


def test_job_when_enrollment_is_locked_answers_409(client, queue, enrollment):
    cache.set(f"issuance-lock:{enrollment.id}", "other-run", 60)

    response = _post(client, enrollment.id)

    assert response.status_code == 409
    assert Certificate.objects.count() == 0
    assert cache.get(f"issuance-lock:{enrollment.id}") == "other-run"


def test_job_for_unknown_enrollment_is_rejected_without_retry(client, queue):
    response = _post(client, uuid.uuid4())

    assert response.status_code == 200
    assert response.json() == {"status": "rejected", "code": "not_found"}


def test_job_when_infrastructure_fails_answers_503_and_releases_lock(
    client, queue, enrollment, monkeypatch
):
    def _boom(*args, **kwargs):
        raise OperationalError("db down")

    monkeypatch.setattr(IssuanceService, "process_chunk", _boom)

    response = _post(client, enrollment.id)

    assert response.status_code == 503
    assert cache.get(f"issuance-lock:{enrollment.id}") is None


def test_job_with_invalid_body_is_rejected(client, queue):
    response = client.post(
        URL, "nope", content_type="application/json", HTTP_X_QUEUE_SECRET=SECRET
    )

    assert response.status_code == 400


def test_job_releases_the_lock_before_publishing_the_next_chunk(client, queue, enrollment):
    seen = []
    queue.enqueue = lambda enrollment_id: seen.append(
        cache.get(f"issuance-lock:{enrollment_id}")
    )

    _post(client, enrollment.id)

    assert seen == [None]
