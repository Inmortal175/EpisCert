"""API de firmantes, órdenes de emisión y requisito de firma (RF-26, RN-26.11..RN-26.14)."""
import io

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.application.registry import get_repository, register_repository
from apps.infrastructure.signing.certificate_trust import PyHankoCertificateTrust
from apps.infrastructure.signing.pades_verifier import PadesOrderSignatureVerifier
from tests.integration._order_factories import make_ready_enrollment
from tests.unit._signing_fixtures import (
    certificate_der,
    make_ca,
    make_crl,
    make_identity,
    sign_pdf,
)

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-26")]

ORDERS = "/api/v1/issuance-orders"


@pytest.fixture(scope="module")
def ca():
    return make_ca()


@pytest.fixture(scope="module")
def ana(ca):
    return make_identity("12345678", given_name="Ana", surname="PRUEBA LOPEZ", ca=ca)


@pytest.fixture(autouse=True)
def _storage_and_trust(storage_tmp, ca):
    """Almacenamiento temporal y confianza sintética; restaura el registro al terminar."""
    names = ("order_signature_verifier", "certificate_trust")
    previous = {}
    for name in names:
        try:
            previous[name] = get_repository(name)
        except RuntimeError:
            previous[name] = None
    register_repository("order_signature_verifier", PadesOrderSignatureVerifier())
    register_repository(
        "certificate_trust",
        PyHankoCertificateTrust(trust_roots_der=[certificate_der(ca[0])], crls_der=[make_crl(ca)]),
    )
    yield
    for name, value in previous.items():
        if value is not None:
            register_repository(name, value)


@pytest.fixture
def client(db):
    get_user_model().objects.create_user(username="admin", password="secret-pass-123")
    api = APIClient()
    api.post(
        "/api/v1/auth/login", {"username": "admin", "password": "secret-pass-123"}, format="json"
    )
    return api


def _create_order(client, enrollment, slots=None):
    return client.post(
        ORDERS,
        {"enrollment_id": str(enrollment.id), "slots": slots or [{"role": "Director"}]},
        format="json",
    )


def _pdf(client, order_id) -> bytes:
    return client.get(f"{ORDERS}/{order_id}/pdf").content


def _upload(client, order_id, data: bytes, name="orden.pdf"):
    file = io.BytesIO(data)
    file.name = name
    return client.post(f"{ORDERS}/{order_id}/signatures", {"file": file}, format="multipart")


# --- Seguridad -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/v1/signers"),
        ("post", "/api/v1/signers"),
        ("get", ORDERS),
        ("post", ORDERS),
        ("get", "/api/v1/signing-settings"),
        ("put", "/api/v1/signing-settings"),
    ],
)
def test_endpoints_require_authentication(method, path):
    assert getattr(APIClient(), method)(path).status_code in (401, 403)


# --- Firmantes -------------------------------------------------------------------------------


def test_register_list_and_remove_a_signer(client):
    created = client.post(
        "/api/v1/signers", {"dni": "12345678", "full_name": "Ana Prueba"}, format="json"
    )
    assert created.status_code == 201
    assert created.json() == {"dni": "12345678", "full_name": "Ana Prueba", "active": True}

    listed = client.get("/api/v1/signers").json()
    assert [s["dni"] for s in listed] == ["12345678"]

    assert client.delete("/api/v1/signers/12345678").status_code == 204
    assert client.get("/api/v1/signers").json()[0]["active"] is False


def test_register_signer_rejects_invalid_and_duplicate_dni(client):
    bad = client.post("/api/v1/signers", {"dni": "123", "full_name": "X"}, format="json")
    assert bad.status_code == 400 and bad.json()["code"] == "invalid_dni"
    client.post("/api/v1/signers", {"dni": "12345678", "full_name": "Ana"}, format="json")
    dup = client.post("/api/v1/signers", {"dni": "12345678", "full_name": "Ana"}, format="json")
    assert dup.status_code == 409 and dup.json()["code"] == "signer_already_registered"


# --- Crear y consultar ------------------------------------------------------------------------


def test_create_order_returns_the_awaiting_detail(client):
    enrollment = make_ready_enrollment(3)
    response = _create_order(client, enrollment, [{"role": "Director"}, {"role": "Decano"}])

    assert response.status_code == 201
    body = response.json()
    assert body["state"] == "awaiting_signatures"
    assert (body["participants_count"], body["required_signatures"], body["signed"]) == (3, 2, 0)
    assert body["missing_slots"] == [1, 2]
    assert [s["role"] for s in body["slots"]] == ["Director", "Decano"]
    assert body["slots"][0]["signature"] is None
    assert body["code"].startswith("OE-")
    assert client.get(f"{ORDERS}/{body['id']}").json()["id"] == body["id"]


def test_list_orders_can_be_filtered_by_enrollment(client):
    first = make_ready_enrollment(2, code="A", dni_base=70000000)
    second = make_ready_enrollment(2, code="B", dni_base=71000000)
    _create_order(client, first)
    _create_order(client, second)

    all_orders = client.get(ORDERS).json()
    only_first = client.get(f"{ORDERS}?enrollment_id={first.id}").json()
    assert len(all_orders) == 2 and len(only_first) == 1


@pytest.mark.parametrize(
    ("payload", "status", "code"),
    [
        ({"slots": [{"role": "x"}]}, 400, "validation_error"),
        ({"enrollment_id": "00000000-0000-0000-0000-000000000000", "slots": [{}]}, 404, "not_found"),
    ],
)
def test_create_order_validates_the_request(client, payload, status, code):
    response = client.post(ORDERS, payload, format="json")
    assert response.status_code == status
    assert response.json()["code"] == code


def test_create_order_rejects_a_second_pending_order_and_too_many_slots(client):
    enrollment = make_ready_enrollment(2)
    _create_order(client, enrollment)
    again = _create_order(client, enrollment)
    assert again.status_code == 409 and again.json()["code"] == "order_already_pending"

    other = make_ready_enrollment(2, code="B", dni_base=71000000)
    many = _create_order(client, other, [{"role": f"R{i}"} for i in range(5)])
    assert many.status_code == 400 and many.json()["code"] == "invalid_required_signatures"


def test_order_not_found_returns_404(client):
    assert client.get(f"{ORDERS}/00000000-0000-0000-0000-000000000000").status_code == 404
    assert client.get(f"{ORDERS}/00000000-0000-0000-0000-000000000000/pdf").status_code == 404


# --- Descargar y firmar ----------------------------------------------------------------------


def test_download_returns_the_order_pdf(client):
    order = _create_order(client, make_ready_enrollment(2)).json()
    response = client.get(f"{ORDERS}/{order['id']}/pdf")
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")
    assert order["code"] in response["Content-Disposition"]


def test_upload_signature_authorizes_a_one_signature_order(client, ana):
    client.post("/api/v1/signers", {"dni": "12345678", "full_name": "Ana"}, format="json")
    order = _create_order(client, make_ready_enrollment(2)).json()

    response = _upload(client, order["id"], sign_pdf(_pdf(client, order["id"]), ana))

    assert response.status_code == 200
    body = response.json()
    assert (body["state"], body["signed"], body["missing_slots"]) == ("authorized", 1, [])
    assert body["slots"][0]["signature"]["signer_dni"] == "12345678"
    assert body["slots"][0]["signature"]["signer_name"] == "Ana"
    assert "revocation_method" in body["slots"][0]["signature"]


def test_upload_is_idempotent(client, ana):
    client.post("/api/v1/signers", {"dni": "12345678", "full_name": "Ana"}, format="json")
    order = _create_order(client, make_ready_enrollment(2)).json()
    signed = sign_pdf(_pdf(client, order["id"]), ana)
    _upload(client, order["id"], signed)
    again = _upload(client, order["id"], signed)
    assert again.status_code == 200 and again.json()["signed"] == 1


def test_upload_from_an_unregistered_signer_is_rejected_with_its_reason(client, ana):
    order = _create_order(client, make_ready_enrollment(2)).json()
    response = _upload(client, order["id"], sign_pdf(_pdf(client, order["id"]), ana))
    assert response.status_code == 403
    assert response.json()["code"] == "signer_not_authorized"
    assert client.get(f"{ORDERS}/{order['id']}").json()["signed"] == 0


@pytest.mark.parametrize(
    ("payload", "status", "code"),
    [
        (b"esto no es un pdf", 400, "invalid_pdf"),
        (b"%PDF-1.7\n1 0 obj << /JavaScript (x) >> endobj\n%%EOF", 400, "pdf_has_javascript"),
        (b"%PDF-1.7\n" + b"x" * (6 * 1024 * 1024), 413, "signed_pdf_too_large"),
    ],
)
def test_upload_rejects_bad_files(client, payload, status, code):
    order = _create_order(client, make_ready_enrollment(2)).json()
    response = _upload(client, order["id"], payload)
    assert response.status_code == status and response.json()["code"] == code


def test_upload_without_a_file_is_a_validation_error(client):
    order = _create_order(client, make_ready_enrollment(2)).json()
    response = client.post(f"{ORDERS}/{order['id']}/signatures", {}, format="multipart")
    assert response.status_code == 400 and response.json()["code"] == "validation_error"


def test_upload_of_a_pdf_from_another_order_is_rejected(client, ana):
    client.post("/api/v1/signers", {"dni": "12345678", "full_name": "Ana"}, format="json")
    first = _create_order(client, make_ready_enrollment(2, code="A", dni_base=70000000)).json()
    second = _create_order(client, make_ready_enrollment(2, code="B", dni_base=71000000)).json()
    response = _upload(client, first["id"], sign_pdf(_pdf(client, second["id"]), ana))
    assert response.status_code == 422
    assert response.json()["code"] == "signed_pdf_not_derived_from_order"


# --- Anular ----------------------------------------------------------------------------------


def test_void_marks_the_order_and_requires_a_reason(client):
    order = _create_order(client, make_ready_enrollment(2)).json()
    no_reason = client.post(f"{ORDERS}/{order['id']}/void", {"reason": " "}, format="json")
    assert no_reason.status_code == 400 and no_reason.json()["code"] == "void_reason_required"

    voided = client.post(f"{ORDERS}/{order['id']}/void", {"reason": "Cambió la lista"}, format="json")
    assert voided.status_code == 200
    assert voided.json()["state"] == "void" and voided.json()["void_reason"] == "Cambió la lista"


def test_upload_into_a_voided_order_returns_409(client, ana):
    client.post("/api/v1/signers", {"dni": "12345678", "full_name": "Ana"}, format="json")
    order = _create_order(client, make_ready_enrollment(2)).json()
    signed = sign_pdf(_pdf(client, order["id"]), ana)
    client.post(f"{ORDERS}/{order['id']}/void", {"reason": "Corrección"}, format="json")
    response = _upload(client, order["id"], signed)
    assert response.status_code == 409 and response.json()["code"] == "order_voided"


# --- Requisito de orden firmada (RN-26.1, RN-26.2) ---------------------------------------------


def test_signing_settings_can_be_read_and_changed_and_changes_are_audited(client):
    from apps.persistence.models import AuditLog

    assert client.get("/api/v1/signing-settings").json() == {"signed_order_required": False}
    response = client.put("/api/v1/signing-settings", {"signed_order_required": True}, format="json")
    assert response.status_code == 200 and response.json() == {"signed_order_required": True}
    assert get_repository("institution_settings").signed_order_required() is True
    client.put("/api/v1/signing-settings", {"signed_order_required": False}, format="json")
    assert get_repository("institution_settings").signed_order_required() is False
    assert AuditLog.objects.filter(action="signed_order_required_changed").count() == 2


def test_signing_settings_rejects_a_non_boolean(client):
    response = client.put("/api/v1/signing-settings", {"signed_order_required": "quizá"}, format="json")
    assert response.status_code == 400
