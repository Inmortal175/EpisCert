"""Asynchronous batch issuance (RF-09, RN-09.12..RN-09.16, INV-06, ADR-026).

`request_issue` decides between the synchronous batch and an enqueued one by
`ISSUANCE_ASYNC_THRESHOLD`. `process_enrollment` is the task body: one
transaction per row, with row lock and re-check, domain errors isolated per row
and infrastructure errors propagated so Celery can retry.
"""
import pytest

from apps.application.issuance import IssuanceService
from apps.domain.exceptions import DomainError
from apps.persistence.models import (
    AuditLog,
    Certificate,
    Person,
    PersonEnrollment,
)
from tests.integration.test_issuance_service_complete import _build_setup

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-09")]


class FakeQueue:
    def __init__(self):
        self.enqueued = []

    def enqueue(self, enrollment_id):
        self.enqueued.append(enrollment_id)


def _add_participants(enrollment, count, start=2):
    rows = []
    for index in range(start, start + count):
        person = Person.objects.create(dni=f"{20000000 + index}", full_name=f"Persona {index}")
        rows.append(
            PersonEnrollment.objects.create(
                enrollment=enrollment,
                person=person,
                source_row=index,
                status="pending",
                row_data={"nota": "15"},
            )
        )
    return rows


def _service(queue=None, threshold=2, **kwargs):
    return IssuanceService(
        issuance_queue=queue if queue is not None else FakeQueue(),
        async_threshold=threshold,
        **kwargs,
    )


@pytest.fixture
def data(storage_tmp):
    data = _build_setup(with_qr=True)
    enrollment = data["enrollment"]
    enrollment.status = "ready"
    enrollment.save(update_fields=["status"])
    return data


# --- request_issue: sync vs async (RN-09.12) -------------------------------


def test_request_issue_when_pending_within_threshold_runs_synchronously(data):
    queue = FakeQueue()

    outcome = _service(queue, threshold=1).request_issue(data["enrollment"].id)

    assert outcome.mode == "sync"
    assert outcome.batch.issued == 1
    assert queue.enqueued == []
    data["enrollment"].refresh_from_db()
    assert data["enrollment"].status == "issued"


def test_request_issue_when_pending_over_threshold_enqueues_after_commit(
    data, django_capture_on_commit_callbacks
):
    _add_participants(data["enrollment"], 2)
    queue = FakeQueue()

    with django_capture_on_commit_callbacks(execute=True):
        outcome = _service(queue, threshold=2).request_issue(data["enrollment"].id)

    assert outcome.mode == "async"
    assert outcome.total == 3
    assert queue.enqueued == [data["enrollment"].id]
    data["enrollment"].refresh_from_db()
    assert data["enrollment"].status == "issuing"
    assert Certificate.objects.count() == 0


def test_request_issue_when_not_committed_does_not_enqueue_yet(
    data, django_capture_on_commit_callbacks
):
    _add_participants(data["enrollment"], 2)
    queue = FakeQueue()

    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        _service(queue, threshold=2).request_issue(data["enrollment"].id)

    assert callbacks
    assert queue.enqueued == []


def test_request_issue_when_enrollment_not_ready_raises_and_enqueues_nothing(data):
    data["enrollment"].status = "draft"
    data["enrollment"].save(update_fields=["status"])
    _add_participants(data["enrollment"], 2)
    queue = FakeQueue()

    with pytest.raises(DomainError) as exc:
        _service(queue, threshold=2).request_issue(data["enrollment"].id)

    assert exc.value.code == "enrollment_not_ready"
    assert queue.enqueued == []


def test_request_issue_when_async_and_no_published_template_raises(data):
    _add_participants(data["enrollment"], 2)
    version = data["version"]
    type(version).objects.filter(pk=version.pk).update(published_at=None)
    queue = FakeQueue()

    with pytest.raises(DomainError) as exc:
        _service(queue, threshold=2).request_issue(data["enrollment"].id)

    assert exc.value.code == "no_published_template"
    assert queue.enqueued == []
    data["enrollment"].refresh_from_db()
    assert data["enrollment"].status == "ready"


def test_request_issue_when_issuing_resumes_by_enqueueing_again(
    data, django_capture_on_commit_callbacks
):
    data["enrollment"].status = "issuing"
    data["enrollment"].save(update_fields=["status"])
    queue = FakeQueue()

    with django_capture_on_commit_callbacks(execute=True):
        outcome = _service(queue, threshold=100).request_issue(data["enrollment"].id)

    assert outcome.mode == "async"
    assert queue.enqueued == [data["enrollment"].id]


# --- process_enrollment: the task body (RN-09.13) ---------------------------


def _issuing(data):
    data["enrollment"].status = "issuing"
    data["enrollment"].save(update_fields=["status"])


def test_process_enrollment_when_pending_rows_issues_all_and_closes_enrollment(data):
    _add_participants(data["enrollment"], 2)
    _issuing(data)

    result = _service().process_enrollment(data["enrollment"].id)

    assert (result.issued, result.errors, result.skipped) == (3, 0, 0)
    assert Certificate.objects.count() == 3
    data["enrollment"].refresh_from_db()
    assert data["enrollment"].status == "issued"
    audit = AuditLog.objects.get(action="enrollment_issued")
    assert audit.metadata == {"issued": 3, "errors": 0, "skipped": 0, "mode": "async"}


def test_process_enrollment_when_run_twice_does_not_duplicate(data):
    _add_participants(data["enrollment"], 1)
    _issuing(data)
    service = _service()

    service.process_enrollment(data["enrollment"].id)
    second = service.process_enrollment(data["enrollment"].id)

    assert (second.issued, second.errors) == (0, 0)
    assert Certificate.objects.count() == 2
    assert AuditLog.objects.filter(action="enrollment_issued").count() == 1


def test_process_enrollment_when_row_issued_meanwhile_skips_it_without_error(
    data, monkeypatch
):
    rows = _add_participants(data["enrollment"], 1)
    _issuing(data)
    service = _service()
    stale = service._person_enrollments.list_pending(data["enrollment"].id)
    monkeypatch.setattr(
        service._person_enrollments, "list_pending", lambda enrollment_id: stale
    )
    # Otra tarea emitió la fila entre el listado y su turno (redelivery).
    PersonEnrollment.objects.filter(pk=rows[0].pk).update(status="issued")

    result = service.process_enrollment(data["enrollment"].id)

    assert result.skipped == 1
    assert result.issued == 1
    assert result.errors == 0
    assert PersonEnrollment.objects.get(pk=rows[0].pk).status == "issued"


def test_process_enrollment_when_a_row_fails_isolates_it_and_finishes(data, monkeypatch):
    rows = _add_participants(data["enrollment"], 2)
    _issuing(data)
    service = _service()
    original = service._render_pdf

    def _render(template_version, snapshot, image_placements):
        if snapshot["values"].get("dni") == rows[0].person.dni:
            raise ValueError("fila inválida")
        return original(template_version, snapshot, image_placements)

    monkeypatch.setattr(service, "_render_pdf", _render)

    result = service.process_enrollment(data["enrollment"].id)

    assert (result.issued, result.errors) == (2, 1)
    assert PersonEnrollment.objects.get(pk=rows[0].pk).status == "error"
    assert result.error_details[0]["person_enrollment_id"] == str(rows[0].pk)
    data["enrollment"].refresh_from_db()
    assert data["enrollment"].status == "issued"


def test_process_enrollment_when_infrastructure_fails_propagates_and_keeps_progress(
    data, monkeypatch
):
    rows = _add_participants(data["enrollment"], 2)
    _issuing(data)
    service = _service()
    original = service._storage.save
    calls = []

    def _flaky_save(content, key):
        calls.append(key)
        if len(calls) == 2:
            raise OSError("storage caído")
        return original(content, key)

    monkeypatch.setattr(service._storage, "save", _flaky_save)

    with pytest.raises(OSError):
        service.process_enrollment(data["enrollment"].id)

    statuses = sorted(PersonEnrollment.objects.values_list("status", flat=True))
    assert statuses == ["issued", "pending", "pending"]  # sin filas en `error`
    assert Certificate.objects.count() == 1
    data["enrollment"].refresh_from_db()
    assert data["enrollment"].status == "issuing"
    assert not AuditLog.objects.filter(action="enrollment_issued").exists()
    assert len(rows) == 2


def test_process_enrollment_when_retried_after_infrastructure_failure_completes(
    data, monkeypatch
):
    _add_participants(data["enrollment"], 2)
    _issuing(data)
    service = _service()
    original = service._storage.save
    state = {"fail": True}

    def _flaky_save(content, key):
        if state["fail"]:
            state["fail"] = False
            raise OSError("storage caído")
        return original(content, key)

    monkeypatch.setattr(service._storage, "save", _flaky_save)

    with pytest.raises(OSError):
        service.process_enrollment(data["enrollment"].id)
    result = service.process_enrollment(data["enrollment"].id)

    assert result.issued == 3
    assert Certificate.objects.count() == 3
    data["enrollment"].refresh_from_db()
    assert data["enrollment"].status == "issued"


def test_process_enrollment_when_already_issued_is_a_noop(data):
    data["enrollment"].status = "issued"
    data["enrollment"].save(update_fields=["status"])

    result = _service().process_enrollment(data["enrollment"].id)

    assert (result.issued, result.errors, result.skipped) == (0, 0, 0)
    assert Certificate.objects.count() == 0


def test_process_enrollment_when_not_found_raises_not_found():
    import uuid

    with pytest.raises(DomainError) as exc:
        _service().process_enrollment(uuid.uuid4())

    assert exc.value.code == "not_found"
