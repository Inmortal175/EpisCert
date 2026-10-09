"""Batch issuance uses the active (vigente) template version (RF-08, RF-09).

Rollback (RN-08.5) must switch the issued version without creating new
versions; already issued certificates keep their original version.
"""
import pytest

from apps.application.issuance import IssuanceService
from apps.application.template_version import TemplateVersionService
from tests.integration.test_issuance_service_complete import _build_setup

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-08")]


def test_issue_batch_uses_active_version_after_rollback(storage_tmp):
    data = _build_setup(with_qr=True)
    version_v1 = data["version"]

    service = TemplateVersionService()
    v2 = service.clone_version(version_v1.template_id)
    service.publish(v2.id)  # v2 becomes active

    # Rollback to v1 (no new version created).
    service.activate(version_v1.id)

    enrollment = data["enrollment"]
    enrollment.status = "ready"
    enrollment.save(update_fields=["status"])

    result = IssuanceService().issue_batch(enrollment.id)

    from apps.persistence.models import Certificate

    certificate = Certificate.objects.get(person_enrollment=data["pe"])
    assert result.issued == 1
    assert certificate.template_version_id == version_v1.id
