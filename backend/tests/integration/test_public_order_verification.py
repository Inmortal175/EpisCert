"""Verificación pública de certificados emitidos bajo una orden firmada (RN-26.21, RN-26.28)."""
import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.application.issuance import IssuanceService
from apps.application.registry import get_repository
from apps.application.signing.service import IssuanceOrderService
from apps.infrastructure.signing.certificate_trust import PyHankoCertificateTrust
from apps.infrastructure.signing.pades_verifier import PadesOrderSignatureVerifier
from apps.persistence.models import Certificate, Signer, VerificationToken
from tests.integration._order_factories import make_issuable_enrollment
from tests.unit._signing_fixtures import (
    NOW,
    certificate_der,
    make_ca,
    make_crl,
    make_identity,
    sign_pdf,
)

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-11"), pytest.mark.rf("RF-26")]

VERIFY = "/api/v1/public/verify/{token}"
ORDER_PDF = "/api/v1/public/certificates/{token}/order"


@pytest.fixture(autouse=True)
def _isolated(storage_tmp):
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(scope="module")
def ca():
    return make_ca()


@pytest.fixture(scope="module")
def ana(ca):
    return make_identity("12345678", given_name="Ana", surname="PRUEBA LOPEZ", ca=ca)


def _service(ca):
    trust = PyHankoCertificateTrust(
        trust_roots_der=[certificate_der(ca[0])], crls_der=[make_crl(ca)]
    )
    return IssuanceOrderService(
        verifier=PadesOrderSignatureVerifier(), trust_checker=trust, clock=lambda: NOW
    )


def _issue_under_order(ca, ana):
    enrollment = make_issuable_enrollment(2)
    Signer.objects.get_or_create(dni="12345678", defaults={"full_name": "Ana Prueba"})
    service = _service(ca)
    order = service.create_order(enrollment.id, [{"role": "Director"}])
    uri, _ = get_repository("issuance_order").latest_pdf(order.id)
    service.import_signature(order.id, sign_pdf(get_repository("storage").get(uri), ana))
    get_repository("institution_settings").set_signed_order_required(True)
    IssuanceService().issue_batch(enrollment.id)
    certificate = Certificate.objects.filter(order=order).first()
    return order, certificate, VerificationToken.objects.get(certificate=certificate).token


def test_certificate_under_an_order_shows_the_order_and_a_valid_proof(ca, ana):
    order, _, token = _issue_under_order(ca, ana)

    body = APIClient().get(VERIFY.format(token=token)).json()

    assert body["order"]["code"] == order.code
    assert (body["order"]["signed"], body["order"]["required_signatures"]) == (1, 1)
    assert body["order"]["proof_valid"] is True
    signer = body["order"]["signers"][0]
    assert signer["name"] == "Ana Prueba"
    assert signer["role"] == "Director"
    assert signer["signed_at"]
    assert body["order"]["signed_pdf_available"] is True


def test_public_payload_never_exposes_signer_dni_or_proof_internals(ca, ana):
    _, _, token = _issue_under_order(ca, ana)
    raw = APIClient().get(VERIFY.format(token=token)).content.decode()
    assert "12345678" not in raw
    for forbidden in ("signer_dni", "data_root", "order_salt", "leaf", "order_proof"):
        assert forbidden not in raw


def test_certificate_without_an_order_has_no_order_block():
    enrollment = make_issuable_enrollment(1)
    IssuanceService().issue_batch(enrollment.id)
    token = VerificationToken.objects.get().token
    assert APIClient().get(VERIFY.format(token=token)).json()["order"] is None


def test_signed_order_pdf_is_downloadable_from_the_token(ca, ana):
    _, _, token = _issue_under_order(ca, ana)
    response = APIClient().get(ORDER_PDF.format(token=token))
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert b"".join(response.streaming_content if response.streaming else [response.content]).startswith(b"%PDF")


def test_order_pdf_of_a_certificate_without_order_is_404():
    enrollment = make_issuable_enrollment(1)
    IssuanceService().issue_batch(enrollment.id)
    token = VerificationToken.objects.get().token
    assert APIClient().get(ORDER_PDF.format(token=token)).status_code == 404


def test_unknown_token_is_404_on_the_order_pdf():
    assert APIClient().get(ORDER_PDF.format(token="no-existe")).status_code == 404


def _proof_case():
    from apps.domain.signing.merkle import inclusion_proofs, leaf_hash, merkle_root

    leaves = [leaf_hash(b"s" * 16, {"n": i}) for i in range(3)]
    proofs = inclusion_proofs(leaves)
    order = type("O", (), {"participants_count": 3, "data_root": merkle_root(leaves).hex()})()
    rows = [{"index": i, "leaf": leaf.hex()} for i, leaf in enumerate(leaves)]
    return leaves, proofs, order, rows


def _certificate(index, proof):
    return type("C", (), {"order_leaf_index": index, "order_proof": [p.hex() for p in proof]})()


def test_a_correct_proof_is_valid():
    from apps.application.verification.service import VerificationService

    _, proofs, order, rows = _proof_case()
    assert VerificationService._proof_is_valid(_certificate(1, proofs[1]), order, rows) is True


@pytest.mark.parametrize("case", ["wrong_proof", "wrong_index", "bad_hex", "missing_leaf"])
def test_a_tampered_or_malformed_proof_is_invalid(case):
    from apps.application.verification.service import VerificationService

    _, proofs, order, rows = _proof_case()
    certificate = {
        "wrong_proof": _certificate(1, proofs[2]),
        "wrong_index": _certificate(0, proofs[1]),
        "bad_hex": _certificate(1, [])._replace if False else type(
            "C", (), {"order_leaf_index": 1, "order_proof": ["zz"]}
        )(),
        "missing_leaf": _certificate(9, proofs[1]),
    }[case]
    assert VerificationService._proof_is_valid(certificate, order, rows) is False
