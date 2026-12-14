"""Bloqueo de la promoción (RN-26.9): cambiar participantes anula la orden viva."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.application.registry import get_repository
from apps.persistence.models import AuditLog, IssuanceOrder
from tests.integration._order_factories import make_ready_enrollment

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.rf("RF-26"),
    pytest.mark.inv("INV-15"),
]


@pytest.fixture(autouse=True)
def _storage(storage_tmp):
    yield


@pytest.fixture
def client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    api = APIClient()
    api.post(
        "/api/v1/auth/login", {"username": "admin", "password": "secret-pass-123"}, format="json"
    )
    return api


def _order(client, enrollment):
    response = client.post(
        "/api/v1/issuance-orders",
        {"enrollment_id": str(enrollment.id), "slots": [{"role": "Director"}]},
        format="json",
    )
    assert response.status_code == 201, response.content
    return response.json()["id"]


def _state(client, order_id):
    return client.get(f"/api/v1/issuance-orders/{order_id}").json()["state"]


def test_editing_a_participant_voids_the_live_order(client):
    enrollment = make_ready_enrollment(2)
    order_id = _order(client, enrollment)
    person_enrollment = enrollment.person_enrollments.first()

    response = client.patch(
        f"/api/v1/enrollments/{enrollment.id}/person-enrollments/{person_enrollment.id}",
        {"row_data": {"nota": "99"}},
        format="json",
    )

    assert response.status_code == 200
    assert _state(client, order_id) == "void"
    order = IssuanceOrder.objects.get(id=order_id)
    assert "participante" in order.void_reason
    assert AuditLog.objects.filter(action="issuance_order_voided").exists()


def test_a_new_order_can_be_created_after_the_lock(client):
    enrollment = make_ready_enrollment(2)
    first = _order(client, enrollment)
    person_enrollment = enrollment.person_enrollments.first()
    client.patch(
        f"/api/v1/enrollments/{enrollment.id}/person-enrollments/{person_enrollment.id}",
        {"row_data": {"nota": "99"}},
        format="json",
    )
    assert _order(client, enrollment) != first


def test_editing_without_a_live_order_changes_nothing_else(client):
    enrollment = make_ready_enrollment(2)
    person_enrollment = enrollment.person_enrollments.first()
    response = client.patch(
        f"/api/v1/enrollments/{enrollment.id}/person-enrollments/{person_enrollment.id}",
        {"row_data": {"nota": "99"}},
        format="json",
    )
    assert response.status_code == 200
    assert not AuditLog.objects.filter(action="issuance_order_voided").exists()


def test_failed_edit_does_not_void_the_order(client):
    enrollment = make_ready_enrollment(2)
    order_id = _order(client, enrollment)
    response = client.patch(
        f"/api/v1/enrollments/{enrollment.id}/person-enrollments/00000000-0000-0000-0000-000000000000",
        {"row_data": {"nota": "99"}},
        format="json",
    )
    assert response.status_code == 404
    assert _state(client, order_id) == "awaiting_signatures"


def test_service_voids_every_live_order_of_the_enrollment(client):
    from apps.application.signing.service import IssuanceOrderService

    enrollment = make_ready_enrollment(2)
    order_id = _order(client, enrollment)
    count = IssuanceOrderService().void_live_orders(enrollment.id, "cambió algo", actor="admin")
    assert count == 1
    assert _state(client, order_id) == "void"
    assert IssuanceOrderService().void_live_orders(enrollment.id, "otra vez") == 0
    assert get_repository("issuance_order") is not None


def _issuable_with_order(client, code="PY", dni_base=70000000):
    from tests.integration._order_factories import make_issuable_enrollment

    enrollment = make_issuable_enrollment(2, code=code, dni_base=dni_base)
    return enrollment, _order(client, enrollment)


def _clone(enrollment):
    from apps.application.template_version import TemplateVersionService
    from apps.persistence.models import Template

    template = Template.objects.get(certificate_type=enrollment.certificate_type)
    return TemplateVersionService().clone_version(template.id)


def test_publishing_a_new_template_version_voids_the_live_order(client):
    enrollment, order_id = _issuable_with_order(client)
    version = _clone(enrollment)

    response = client.post(f"/api/v1/template-versions/{version.id}/publish")

    assert response.status_code == 200
    assert _state(client, order_id) == "void"
    assert "plantilla" in IssuanceOrder.objects.get(id=order_id).void_reason
    assert AuditLog.objects.filter(action="issuance_order_voided").exists()


def test_activating_another_template_version_voids_the_live_order(client):
    from apps.application.template_version import TemplateVersionService
    from tests.integration._order_factories import make_issuable_enrollment

    enrollment = make_issuable_enrollment(2)
    v1 = enrollment.certificate_type.templates.first().versions.get(version=1)
    v2 = _clone(enrollment)
    TemplateVersionService().publish(v2.id)  # v2 queda vigente antes de crear la orden
    order_id = _order(client, enrollment)

    response = client.post(f"/api/v1/template-versions/{v1.id}/activate")

    assert response.status_code == 200
    assert _state(client, order_id) == "void"


def test_a_template_change_leaves_other_certificate_types_and_issued_promotions_alone(client):
    enrollment, order_id = _issuable_with_order(client, code="PY")
    other, other_order = _issuable_with_order(client, code="OT", dni_base=71000000)
    done, done_order = _issuable_with_order(client, code="DN", dni_base=72000000)
    type(done).objects.filter(pk=done.pk).update(status="issued")

    client.post(f"/api/v1/template-versions/{_clone(enrollment).id}/publish")

    assert _state(client, order_id) == "void"
    assert _state(client, other_order) != "void"
    assert _state(client, done_order) != "void"
