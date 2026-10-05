"""Integration tests for the complete IssuanceService (US-04, RF-09)."""
from hashlib import sha256

import pytest
from django.conf import settings

from apps.application.issuance import IssuanceService
from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError
from apps.domain.qr.generator import QrGenerator
from apps.domain.rendering import RenderingService
from apps.domain.rendering.qr_injector import inject_qr

pytestmark = pytest.mark.django_db


def _build_setup(*, with_qr=True):
    from apps.persistence.models import (
        Asset,
        CertificateType,
        Enrollment,
        FieldDefinition,
        FieldPlacement,
        ImagePlacement,
        ParagraphFormat,
        Person,
        PersonEnrollment,
        Template,
        TemplateVersion,
    )

    ctype = CertificateType.objects.create(code="PY", name="Python")
    template = Template.objects.create(certificate_type=ctype, name="Diploma")
    version = TemplateVersion.objects.create(
        template=template,
        version=1,
        pdf_uri="s3://x.pdf",
        pdf_sha256="0" * 64,
        page_count=1,
        width_pt=595.0,
        height_pt=842.0,
        pdf_presigned=False,
    )
    field = FieldDefinition.objects.create(
        certificate_type=ctype,
        key="nombre",
        label="Nombre",
        source="person",
        source_path="full_name",
        data_type="text",
        required=True,
    )
    placement = FieldPlacement.objects.create(
        template_version=version,
        field_definition=field,
        page=1,
        x_ratio=0.1,
        y_ratio=0.2,
        w_ratio=0.4,
        h_ratio=0.05,
    )
    ParagraphFormat.objects.create(field_placement=placement)

    qr_placement = None
    if with_qr:
        qr_asset = Asset.objects.create(
            kind="qr", uri="qr://placeholder", sha256="0" * 64, mime="image/png"
        )
        qr_placement = ImagePlacement.objects.create(
            template_version=version,
            asset=qr_asset,
            page=1,
            x_ratio=0.8,
            y_ratio=0.8,
            w_ratio=0.15,
            h_ratio=0.1,
        )
    version.publish()

    person = Person.objects.create(dni="12345678", full_name="Juan Pérez")
    enrollment = Enrollment.objects.create(
        certificate_type=ctype, name="Promo 2025-1", status="issuing"
    )
    person_enrollment = PersonEnrollment.objects.create(
        enrollment=enrollment,
        person=person,
        source_row=1,
        status="pending",
        row_data={"nota": "18"},
    )
    return {
        "version": version,
        "pe": person_enrollment,
        "enrollment": enrollment,
        "qr_placement": qr_placement,
    }


@pytest.fixture
def setup(db, storage_tmp):
    return _build_setup(with_qr=True)


def _storage():
    return get_repository("storage")


def test_issue_generates_real_pdf(setup):
    certificate = IssuanceService().issue(setup["pe"], setup["version"])
    assert certificate.pdf_uri.startswith("file://")
    assert certificate.pdf_sha256 != "0" * 64
    assert _storage().exists(certificate.pdf_uri)


def test_issue_injects_qr(setup):
    certificate = IssuanceService().issue(setup["pe"], setup["version"])
    intermediate = RenderingService(asset_loader=_storage().get).render(
        setup["version"], certificate.data_snapshot, []
    )
    assert sha256(intermediate).hexdigest() != certificate.pdf_sha256


def test_issue_creates_verification_token(setup):
    certificate = IssuanceService().issue(setup["pe"], setup["version"])
    assert certificate.verification_token.token


def test_issue_is_idempotent_with_real_render(setup):
    service = IssuanceService()
    first = service.issue(setup["pe"], setup["version"])
    second = service.issue(setup["pe"], setup["version"])
    assert first.id == second.id
    assert first.pdf_sha256 == second.pdf_sha256


def test_issue_persists_pdf_in_storage(setup):
    certificate = IssuanceService().issue(setup["pe"], setup["version"])
    assert _storage().exists(certificate.pdf_uri)


def test_issue_pdf_sha256_matches_stored_file(setup):
    certificate = IssuanceService().issue(setup["pe"], setup["version"])
    stored = _storage().get(certificate.pdf_uri)
    assert sha256(stored).hexdigest() == certificate.pdf_sha256


def test_issue_requires_issuing_enrollment(setup):
    setup["enrollment"].status = "draft"
    setup["enrollment"].save(update_fields=["status"])
    with pytest.raises(DomainError, match="enrollment_not_issuing"):
        IssuanceService().issue(setup["pe"], setup["version"])


def test_issue_without_qr_placement_fails(db, storage_tmp):
    data = _build_setup(with_qr=False)
    with pytest.raises(DomainError, match="no_qr_placement"):
        IssuanceService().issue(data["pe"], data["version"])


def test_issue_pipeline_is_deterministic(setup):
    certificate = IssuanceService().issue(setup["pe"], setup["version"])
    token = certificate.verification_token.token

    intermediate = RenderingService(asset_loader=_storage().get).render(
        setup["version"], certificate.data_snapshot, []
    )
    qr_png = QrGenerator().generate(f"{settings.PUBLIC_BASE_URL}/verify/{token}")
    final = inject_qr(
        intermediate,
        qr_png,
        setup["qr_placement"],
        setup["version"].width_pt,
        setup["version"].height_pt,
    )
    assert sha256(final).hexdigest() == certificate.pdf_sha256


class _BrokenRendering:
    def render(self, *args, **kwargs):
        raise RuntimeError("render boom")


class _BrokenQr:
    def generate(self, payload):
        raise RuntimeError("qr boom")


def test_issue_render_failure_marks_person_enrollment_error(setup):
    from apps.persistence.models import AuditLog, Certificate

    service = IssuanceService(rendering_service=_BrokenRendering())
    with pytest.raises(RuntimeError, match="render boom"):
        service.issue(setup["pe"], setup["version"])

    setup["pe"].refresh_from_db()
    assert setup["pe"].status == "error"
    assert "render boom" in setup["pe"].error_message
    assert Certificate.objects.filter(person_enrollment=setup["pe"]).count() == 0
    assert AuditLog.objects.filter(action="issuance_failed").exists()


def test_issue_qr_injection_failure_marks_person_enrollment_error(setup):
    from apps.persistence.models import AuditLog, Certificate

    service = IssuanceService(qr_generator=_BrokenQr())
    with pytest.raises(RuntimeError, match="qr boom"):
        service.issue(setup["pe"], setup["version"])

    setup["pe"].refresh_from_db()
    assert setup["pe"].status == "error"
    assert "qr boom" in setup["pe"].error_message
    assert Certificate.objects.filter(person_enrollment=setup["pe"]).count() == 0
    assert AuditLog.objects.filter(action="issuance_failed").exists()
