"""Integration tests for TemplateVersionService (US-02, US-03)."""
import pytest

from apps.application.template_version import TemplateVersionService
from apps.domain.exceptions import DomainError

pytestmark = pytest.mark.django_db


@pytest.fixture
def draft(db):
    from apps.persistence.models import (
        Asset,
        CertificateType,
        FieldDefinition,
        FieldPlacement,
        ImagePlacement,
        ParagraphFormat,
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
    asset = Asset.objects.create(
        kind="signature", uri="s3://sig.png", sha256="0" * 64, mime="image/png"
    )
    ImagePlacement.objects.create(
        template_version=version,
        asset=asset,
        page=1,
        x_ratio=0.1,
        y_ratio=0.2,
        w_ratio=0.4,
        h_ratio=0.05,
    )
    return {
        "ctype": ctype,
        "template": template,
        "version": version,
        "field": field,
        "placement": placement,
        "asset": asset,
    }


@pytest.mark.rf("RF-08")
@pytest.mark.inv("INV-01")
def test_publish_sets_published_at(draft):
    published = TemplateVersionService().publish(draft["version"].id)
    draft["version"].refresh_from_db()
    assert published.published_at is not None
    assert draft["version"].published_at is not None


@pytest.mark.rf("RF-08")
@pytest.mark.inv("INV-01")
def test_publish_twice_fails(draft):
    service = TemplateVersionService()
    service.publish(draft["version"].id)
    with pytest.raises(DomainError, match="version_already_published"):
        service.publish(draft["version"].id)


@pytest.mark.rf("RF-08")
@pytest.mark.inv("INV-01")
def test_publish_without_field_placements_fails(draft):
    from apps.persistence.models import FieldPlacement

    FieldPlacement.objects.filter(template_version=draft["version"]).delete()
    with pytest.raises(DomainError, match="template_has_no_placements"):
        TemplateVersionService().publish(draft["version"].id)


@pytest.mark.rf("RF-08")
@pytest.mark.inv("INV-01")
def test_publish_records_audit_log(draft):
    from apps.persistence.models import AuditLog

    TemplateVersionService().publish(draft["version"].id)
    log = AuditLog.objects.get(action="template_version_published")
    assert log.entity_type == "TemplateVersion"
    assert log.entity_id == draft["version"].id


@pytest.mark.rf("RF-08")
def test_publish_sets_active_version(draft):
    TemplateVersionService().publish(draft["version"].id)

    draft["ctype"].refresh_from_db()
    assert draft["ctype"].active_version_id == draft["version"].id


@pytest.mark.rf("RF-08")
def test_activate_switches_active_version_without_new_version(draft):
    from apps.persistence.models import TemplateVersion

    service = TemplateVersionService()
    service.publish(draft["version"].id)
    v2 = service.clone_version(draft["template"].id)
    service.publish(v2.id)
    draft["ctype"].refresh_from_db()
    assert draft["ctype"].active_version_id == v2.id
    count_before = TemplateVersion.objects.count()

    service.activate(draft["version"].id)

    draft["ctype"].refresh_from_db()
    assert draft["ctype"].active_version_id == draft["version"].id
    assert TemplateVersion.objects.count() == count_before


@pytest.mark.rf("RF-08")
def test_activate_requires_published_version(draft):
    with pytest.raises(DomainError, match="version_not_published"):
        TemplateVersionService().activate(draft["version"].id)


@pytest.mark.rf("RF-08")
@pytest.mark.inv("INV-01")
def test_get_for_update_returns_row(draft):
    from django.db import transaction

    from apps.persistence.repositories.template_version import (
        DjangoTemplateVersionRepository,
    )

    repository = DjangoTemplateVersionRepository()
    with transaction.atomic():
        result = repository.get_for_update(draft["version"].id)
    assert result is not None
    assert result.id == draft["version"].id


@pytest.mark.django_db(transaction=True)
def test_get_for_update_requires_transaction():
    from django.db import transaction

    from apps.persistence.models import CertificateType, Template, TemplateVersion
    from apps.persistence.repositories.template_version import (
        DjangoTemplateVersionRepository,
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
    repository = DjangoTemplateVersionRepository()

    # Outside an explicit transaction (autocommit) the lock cannot be taken.
    with pytest.raises(Exception):  # noqa: B017 - any failure proves no own txn
        repository.get_for_update(version.id)

    # Inside a transaction it works.
    with transaction.atomic():
        assert repository.get_for_update(version.id) is not None


@pytest.mark.rf("RF-08")
@pytest.mark.inv("INV-01")
def test_publish_nonexistent_template_version_fails(db):
    import uuid

    with pytest.raises(DomainError, match="not_found"):
        TemplateVersionService().publish(uuid.uuid4())


@pytest.mark.rf("RF-06")
def test_clone_version_creates_new_draft(draft):
    service = TemplateVersionService()
    service.publish(draft["version"].id)

    target = service.clone_version(draft["template"].id)

    assert target.version == 2
    assert target.published_at is None
    assert target.pdf_uri == draft["version"].pdf_uri


@pytest.mark.rf("RF-06")
def test_clone_version_copies_placements(draft):
    from apps.persistence.models import (
        FieldPlacement,
        ImagePlacement,
        ParagraphFormat,
    )

    service = TemplateVersionService()
    service.publish(draft["version"].id)
    target = service.clone_version(draft["template"].id)

    assert FieldPlacement.objects.filter(template_version=target).count() == 1
    new_placement = FieldPlacement.objects.get(template_version=target)
    assert ParagraphFormat.objects.filter(field_placement=new_placement).exists()
    assert ImagePlacement.objects.filter(template_version=target).count() == 1


@pytest.mark.rf("RF-06")
def test_clone_version_of_published_keeps_original_immutable(draft):
    from decimal import Decimal

    from apps.persistence.models import FieldPlacement

    service = TemplateVersionService()
    service.publish(draft["version"].id)
    target = service.clone_version(draft["template"].id)

    new_placement = FieldPlacement.objects.get(template_version=target)
    new_placement.x_ratio = 0.5
    new_placement.save()  # draft target: allowed

    original = FieldPlacement.objects.get(template_version=draft["version"])
    assert original.x_ratio == Decimal("0.1")


@pytest.mark.rf("RF-06")
def test_clone_version_without_published_version_fails(draft):
    with pytest.raises(DomainError, match="no_published_version"):
        TemplateVersionService().clone_version(draft["template"].id)


@pytest.mark.rf("RF-06")
def test_clone_version_records_audit_log(draft):
    from apps.persistence.models import AuditLog

    service = TemplateVersionService()
    service.publish(draft["version"].id)
    target = service.clone_version(draft["template"].id)

    log = AuditLog.objects.get(action="template_version_cloned")
    assert log.entity_id == target.id
    assert log.metadata["source_version_id"] == str(draft["version"].id)
    assert log.metadata["version"] == 2


@pytest.mark.rf("RF-06")
def test_clone_version_with_new_pdf_replaces_pdf(draft, storage_tmp):
    from io import BytesIO

    from pypdf import PdfWriter

    service = TemplateVersionService()
    service.publish(draft["version"].id)

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=100)
    buffer = BytesIO()
    writer.write(buffer)

    target = service.clone_version(
        draft["template"].id, pdf_bytes=buffer.getvalue()
    )

    assert target.pdf_uri != draft["version"].pdf_uri
    assert target.pdf_sha256 != draft["version"].pdf_sha256
    assert float(target.width_pt) == 200.0
    assert float(target.height_pt) == 100.0


@pytest.mark.slow
@pytest.mark.django_db(transaction=True)
@pytest.mark.flaky(reruns=3)
def test_publish_is_atomic_under_concurrency():
    """Best-effort concurrency check.

    The real guarantee is SELECT ... FOR UPDATE (ADR-007) plus the INV-01
    trigger. This test verifies that the lock serializes concurrent
    publications: exactly one wins and the other gets
    version_already_published.
    """
    import threading
    import time

    from django.db import connection

    from apps.persistence.models import (
        CertificateType,
        FieldDefinition,
        FieldPlacement,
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
    FieldPlacement.objects.create(
        template_version=version,
        field_definition=field,
        page=1,
        x_ratio=0.1,
        y_ratio=0.2,
        w_ratio=0.4,
        h_ratio=0.05,
    )

    results: list[str] = []
    errors: list[str] = []

    def worker(index: int) -> None:
        time.sleep(0.01 * index)
        try:
            TemplateVersionService().publish(version.id)
            results.append("ok")
        except DomainError as exc:
            errors.append(str(exc))
        finally:
            connection.close()

    threads = [threading.Thread(target=worker, args=(index,)) for index in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(results) == 1
    assert len(errors) == 1
    assert "version_already_published" in errors[0]
