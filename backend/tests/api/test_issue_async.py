"""API: `POST /enrollments/{id}/issue` sync vs async (RF-09, RN-09.12, RN-09.14, RN-09.15)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.infrastructure.celery.tasks import issue_enrollment_batch
from apps.persistence.models import Certificate, Person, PersonEnrollment
from tests.api.test_enrollments import _published_setup

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-09")]


@pytest.fixture
def auth_client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    client = APIClient()
    client.post(
        "/api/v1/auth/login",
        {"username": "admin", "password": "secret-pass-123"},
        format="json",
    )
    return client


def _more_participants(enrollment, count):
    for index in range(2, 2 + count):
        person = Person.objects.create(dni=f"{30000000 + index}", full_name=f"P {index}")
        PersonEnrollment.objects.create(
            enrollment=enrollment,
            person=person,
            source_row=index,
            status="pending",
            row_data={"nota": "12"},
        )


def test_issue_when_batch_over_threshold_returns_202_and_marks_issuing(
    auth_client, storage_tmp, settings
):
    settings.ISSUANCE_ASYNC_THRESHOLD = 1
    data = _published_setup()
    _more_participants(data["enrollment"], 1)

    response = auth_client.post(f"/api/v1/enrollments/{data['enrollment'].id}/issue")

    assert response.status_code == 202
    body = response.json()
    assert body == {
        "enrollment_id": str(data["enrollment"].id),
        "status": "issuing",
        "mode": "async",
        "total": 2,
    }
    assert response["Location"].endswith(f"/api/v1/enrollments/{data['enrollment'].id}")
    data["enrollment"].refresh_from_db()
    assert data["enrollment"].status == "issuing"
    assert Certificate.objects.count() == 0


def test_issue_when_batch_over_threshold_enqueues_task_after_commit(
    auth_client, storage_tmp, settings, monkeypatch, django_capture_on_commit_callbacks
):
    settings.ISSUANCE_ASYNC_THRESHOLD = 1
    data = _published_setup()
    _more_participants(data["enrollment"], 1)
    sent = []
    monkeypatch.setattr(
        issue_enrollment_batch, "apply_async", lambda *a, **k: sent.append(k["args"])
    )

    with django_capture_on_commit_callbacks(execute=True):
        auth_client.post(f"/api/v1/enrollments/{data['enrollment'].id}/issue")

    assert sent == [[str(data["enrollment"].id)]]


def test_issue_when_batch_within_threshold_stays_synchronous(
    auth_client, storage_tmp, settings
):
    settings.ISSUANCE_ASYNC_THRESHOLD = 100
    data = _published_setup()

    response = auth_client.post(f"/api/v1/enrollments/{data['enrollment'].id}/issue")

    assert response.status_code == 200
    assert response.json()["issued"] == 1


def test_issue_when_issuing_resumes_with_202(
    auth_client, storage_tmp, settings, monkeypatch, django_capture_on_commit_callbacks
):
    data = _published_setup(status="issuing")
    sent = []
    monkeypatch.setattr(
        issue_enrollment_batch, "apply_async", lambda *a, **k: sent.append(k["args"])
    )

    with django_capture_on_commit_callbacks(execute=True):
        response = auth_client.post(f"/api/v1/enrollments/{data['enrollment'].id}/issue")

    assert response.status_code == 202
    assert response.json()["status"] == "issuing"
    assert sent == [[str(data["enrollment"].id)]]


def test_issue_when_enrollment_draft_returns_409_problem(auth_client, storage_tmp):
    data = _published_setup(status="draft")

    response = auth_client.post(f"/api/v1/enrollments/{data['enrollment'].id}/issue")

    assert response.status_code == 409
    assert response.json()["code"] == "enrollment_not_ready"


def test_enrollment_detail_when_issuing_exposes_progress_counts(auth_client, storage_tmp):
    data = _published_setup(status="issuing")

    body = auth_client.get(f"/api/v1/enrollments/{data['enrollment'].id}").json()

    assert body["status"] == "issuing"
    assert body["counts"]["pending"] == 1
    assert body["counts"]["issued"] == 0
