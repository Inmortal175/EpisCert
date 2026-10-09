"""Integration test: batch issuance must run inside a single transaction.

Regression for the latent bug where `issue_batch` used `SELECT ... FOR UPDATE`
outside `atomic()`. Under pytest's default transactional wrapping the bug is
hidden; running with a real (non-wrapped) transaction exposes it as a
`TransactionManagementError` (RN-09.7).
"""
import pytest

from apps.application.issuance import IssuanceService
from tests.integration.test_issuance_service_complete import _build_setup

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.rf("RF-09")]


def test_issue_batch_runs_inside_a_transaction(storage_tmp):
    data = _build_setup(with_qr=True)
    enrollment = data["enrollment"]
    enrollment.status = "ready"
    enrollment.save(update_fields=["status"])

    result = IssuanceService().issue_batch(enrollment.id)

    enrollment.refresh_from_db()
    assert result.issued == 1
    assert result.errors == 0
    assert enrollment.status == "issued"
