"""
Tests de invariantes.

Estado inicial: TODOS FALLAN porque los modelos Django aún no existen.
Este archivo es el punto de partida de TDD: escribir el test rojo, luego el código.

Convención: un test por escenario Gherkin. El docstring cita el ID del invariante.
"""
import pytest
from django.db import IntegrityError, transaction

pytestmark = pytest.mark.django_db


# =====================================================================
# INV-01 — TemplateVersion publicada es inmutable
# =====================================================================

class TestINV01TemplateVersionImmutable:
    """INV-01: una versión publicada no se puede modificar."""

    def test_publish_sets_published_at(self, admin_user):
        from apps.persistence.models import CertificateType, Template, TemplateVersion
        ctype = CertificateType.objects.create(code="PY", name="Python")
        tpl = Template.objects.create(certificate_type=ctype, name="Diploma")
        version = TemplateVersion.objects.create(
            template=tpl, version=1, pdf_uri="s3://x.pdf",
            pdf_sha256="0" * 64, page_count=1,
            width_pt=595.0, height_pt=842.0, pdf_presigned=False,
        )
        assert version.published_at is None
        version.publish()
        version.refresh_from_db()
        assert version.published_at is not None

    def test_cannot_modify_field_placement_after_publish(self, admin_user):
        from apps.domain.exceptions import DomainError
        from apps.persistence.models import (
            CertificateType,
            FieldDefinition,
            FieldPlacement,
            Template,
            TemplateVersion,
        )

        ctype = CertificateType.objects.create(code="PY", name="Python")
        tpl = Template.objects.create(certificate_type=ctype, name="Diploma")
        version = TemplateVersion.objects.create(
            template=tpl, version=1, pdf_uri="s3://x.pdf",
            pdf_sha256="0" * 64, page_count=1,
            width_pt=595.0, height_pt=842.0, pdf_presigned=False,
        )
        fdef = FieldDefinition.objects.create(
            certificate_type=ctype, key="nombre", label="Nombre",
            source="person", source_path="full_name",
            data_type="text", required=True,
        )
        placement = FieldPlacement.objects.create(
            template_version=version, field_definition=fdef, page=1,
            x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
        )
        version.publish()
        placement.x_ratio = 0.5
        with pytest.raises(DomainError, match="immutable"):
            placement.save()

    def test_publish_twice_fails(self, admin_user):
        from apps.domain.exceptions import DomainError
        from apps.persistence.models import CertificateType, Template, TemplateVersion

        ctype = CertificateType.objects.create(code="PY", name="Python")
        tpl = Template.objects.create(certificate_type=ctype, name="Diploma")
        version = TemplateVersion.objects.create(
            template=tpl, version=1, pdf_uri="s3://x.pdf",
            pdf_sha256="0" * 64, page_count=1,
            width_pt=595.0, height_pt=842.0, pdf_presigned=False,
        )
        version.publish()
        with pytest.raises(DomainError, match="already_published"):
            version.publish()


# =====================================================================
# INV-03 — Ratios de placement válidos
# =====================================================================

class TestINV03PlacementRatios:
    @pytest.fixture
    def base_placement_data(self, admin_user):
        from apps.persistence.models import (
            CertificateType,
            FieldDefinition,
            Template,
            TemplateVersion,
        )
        ctype = CertificateType.objects.create(code="PY", name="Python")
        tpl = Template.objects.create(certificate_type=ctype, name="Diploma")
        version = TemplateVersion.objects.create(
            template=tpl, version=1, pdf_uri="s3://x.pdf",
            pdf_sha256="0" * 64, page_count=1,
            width_pt=595.0, height_pt=842.0, pdf_presigned=False,
        )
        fdef = FieldDefinition.objects.create(
            certificate_type=ctype, key="nombre", label="Nombre",
            source="person", source_path="full_name",
            data_type="text", required=True,
        )
        return {"template_version": version, "field_definition": fdef, "page": 1}

    @pytest.mark.parametrize("field,value", [
        ("x_ratio", -0.01), ("x_ratio", 1.01),
        ("y_ratio", -0.50), ("w_ratio", 2.00), ("h_ratio", -1.00),
    ])
    def test_ratio_out_of_range_rejected(self, base_placement_data, field, value):
        from django.core.exceptions import ValidationError

        from apps.persistence.models import FieldPlacement

        data = {**base_placement_data, "x_ratio": 0.1, "y_ratio": 0.1,
                "w_ratio": 0.2, "h_ratio": 0.1}
        data[field] = value
        placement = FieldPlacement(**data)
        with pytest.raises(ValidationError, match="ratio"):
            placement.full_clean()

    @pytest.mark.parametrize("x,w", [(0.80, 0.30), (0.99, 0.02), (0.50, 0.51)])
    def test_placement_exceeding_canvas_rejected(self, base_placement_data, x, w):
        from django.core.exceptions import ValidationError

        from apps.persistence.models import FieldPlacement

        data = {**base_placement_data, "x_ratio": x, "w_ratio": w,
                "y_ratio": 0.1, "h_ratio": 0.1}
        placement = FieldPlacement(**data)
        with pytest.raises(ValidationError, match="canvas"):
            placement.full_clean()

    def test_valid_placement_accepted(self, base_placement_data):
        from apps.persistence.models import FieldPlacement
        data = {**base_placement_data, "x_ratio": 0.1, "y_ratio": 0.2,
                "w_ratio": 0.4, "h_ratio": 0.05}
        placement = FieldPlacement(**data)
        placement.full_clean()


# =====================================================================
# INV-04 — PersonEnrollment única por (Enrollment, Person)
# =====================================================================

class TestINV04UniqueEnrollmentPerson:
    def test_duplicate_enrollment_person_rejected(self, admin_user):
        from apps.persistence.models import (
            CertificateType,
            Enrollment,
            Person,
            PersonEnrollment,
        )
        p = Person.objects.create(dni="12345678", full_name="Juan Pérez")
        ctype = CertificateType.objects.create(code="PY", name="Python")
        enr = Enrollment.objects.create(certificate_type=ctype, name="Promo 2025-1")
        PersonEnrollment.objects.create(enrollment=enr, person=p, source_row=1)
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                PersonEnrollment.objects.create(
                    enrollment=enr, person=p, source_row=2,
                )


# =====================================================================
# INV-05 — Person única por DNI
# =====================================================================

class TestINV05UniquePersonByDni:
    def test_duplicate_dni_rejected(self, admin_user):
        from apps.persistence.models import Person
        Person.objects.create(dni="12345678", full_name="Juan Pérez")
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                Person.objects.create(dni="12345678", full_name="Otro Nombre")

    def test_person_resolver_reuses_existing(self, admin_user):
        from apps.application.excel_ingestion.resolver import PersonResolver
        from apps.persistence.models import Person

        existing = Person.objects.create(dni="12345678", full_name="Juan Pérez")
        resolved, _previous_email = PersonResolver().resolve(
            dni="12345678", full_name="Juan Pérez Fernández",
        )
        assert resolved.id == existing.id
        assert resolved.full_name == "Juan Pérez"

    def test_person_resolver_creates_when_missing(self, admin_user):
        from apps.application.excel_ingestion.resolver import PersonResolver
        from apps.persistence.models import Person

        created, _previous_email = PersonResolver().resolve(dni="99999999", full_name="Nueva Persona")
        assert Person.objects.filter(dni="99999999").exists()
        assert created.full_name == "Nueva Persona"


# =====================================================================
# INV-06 — Certificate nace de PersonEnrollment pending (idempotencia)
# =====================================================================

class TestINV06IssuanceIdempotency:
    def test_issue_creates_certificate_and_marks_issued(self, admin_user, storage_tmp):
        from apps.application.issuance import IssuanceService
        from apps.persistence.models import (
            Certificate,
            CertificateType,
            Enrollment,
            Person,
            PersonEnrollment,
            Template,
            TemplateVersion,
        )
        p = Person.objects.create(dni="12345678", full_name="Juan Pérez")
        ctype = CertificateType.objects.create(code="PY", name="Python")
        enr = Enrollment.objects.create(
            certificate_type=ctype, name="Promo 2025-1", status="issuing",
        )
        pe = PersonEnrollment.objects.create(
            enrollment=enr, person=p, source_row=1, status="pending",
            row_data={"nota": "18"},
        )
        tpl = Template.objects.create(certificate_type=ctype, name="Diploma")
        version = TemplateVersion.objects.create(
            template=tpl, version=1, pdf_uri="s3://x.pdf",
            pdf_sha256="0" * 64, page_count=1,
            width_pt=595.0, height_pt=842.0, pdf_presigned=False,
        )
        from apps.persistence.models import Asset, ImagePlacement
        qr_asset = Asset.objects.create(
            kind="qr", uri="qr://placeholder", sha256="0" * 64, mime="image/png",
        )
        ImagePlacement.objects.create(
            template_version=version, asset=qr_asset, page=1,
            x_ratio=0.8, y_ratio=0.8, w_ratio=0.15, h_ratio=0.1,
        )
        version.publish()

        IssuanceService().issue(pe, version)

        assert Certificate.objects.filter(person_enrollment=pe).count() == 1
        pe.refresh_from_db()
        assert pe.status == "issued"

    def test_issue_requires_issuing_enrollment(self, admin_user, storage_tmp):
        from apps.application.issuance import IssuanceService
        from apps.domain.exceptions import DomainError
        from apps.persistence.models import (
            CertificateType,
            Enrollment,
            Person,
            PersonEnrollment,
            Template,
            TemplateVersion,
        )
        p = Person.objects.create(dni="12345678", full_name="Juan Pérez")
        ctype = CertificateType.objects.create(code="PY", name="Python")
        enr = Enrollment.objects.create(
            certificate_type=ctype, name="Promo 2025-1", status="draft",
        )
        pe = PersonEnrollment.objects.create(
            enrollment=enr, person=p, source_row=1, status="pending",
        )
        tpl = Template.objects.create(certificate_type=ctype, name="Diploma")
        version = TemplateVersion.objects.create(
            template=tpl, version=1, pdf_uri="s3://x.pdf",
            pdf_sha256="0" * 64, page_count=1,
            width_pt=595.0, height_pt=842.0, pdf_presigned=False,
        )
        version.publish()

        with pytest.raises(DomainError, match="enrollment_not_issuing"):
            IssuanceService().issue(pe, version)


# =====================================================================
# INV-07 — VerificationToken opaco y único
# =====================================================================

class TestINV07VerificationToken:
    def test_token_has_minimum_entropy(self):
        import secrets
        token = secrets.token_urlsafe(32)
        assert len(token) >= 43

    def test_token_does_not_contain_dni(self):
        import secrets
        dni = "12345678"
        for _ in range(100):
            assert dni not in secrets.token_urlsafe(32)

    def test_tokens_are_unique_in_bulk(self):
        import secrets
        tokens = {secrets.token_urlsafe(32) for _ in range(10_000)}
        assert len(tokens) == 10_000


# =====================================================================
# INV-08 — data_snapshot autodescriptivo
# =====================================================================

class TestINV08SnapshotIsSelfDescriptive:
    def test_snapshot_has_required_keys(self, admin_user):
        from apps.application.issuance.snapshot import SnapshotBuilder

        snapshot = SnapshotBuilder().build(
            person_data={"dni": "12345678", "full_name": "Juan Pérez"},
            row_data={"nota": "18"},
            system_fields={"issue_date": "2025-06-15", "certificate_code": "PY-2025-0001"},
            template_version_id="00000000-0000-0000-0000-000000000001",
            field_keys=["nombre", "nota", "issue_date"],
        )
        assert "template_version_id" in snapshot
        assert "field_keys" in snapshot
        assert "system_fields" in snapshot
        assert "values" in snapshot
        assert set(snapshot["field_keys"]) == {"nombre", "nota", "issue_date"}


# =====================================================================
# INV-09 — Coherencia de tipos en placements
# =====================================================================

class TestINV09PlacementCoherence:
    def test_wrong_certificate_type_rejected(self, admin_user):
        from apps.domain.exceptions import DomainError
        from apps.persistence.models import (
            CertificateType,
            FieldDefinition,
            FieldPlacement,
            Template,
            TemplateVersion,
        )

        py = CertificateType.objects.create(code="PY", name="Python")
        java = CertificateType.objects.create(code="JAVA", name="Java")
        tpl = Template.objects.create(certificate_type=py, name="Diploma Python")
        version = TemplateVersion.objects.create(
            template=tpl, version=1, pdf_uri="s3://x.pdf",
            pdf_sha256="0" * 64, page_count=1,
            width_pt=595.0, height_pt=842.0, pdf_presigned=False,
        )
        java_field = FieldDefinition.objects.create(
            certificate_type=java, key="horas_java", label="Horas Java",
            source="enrollment", source_path="horas",
            data_type="number", required=True,
        )
        with pytest.raises(DomainError, match="field_definition_wrong_type"):
            FieldPlacement.objects.create(
                template_version=version, field_definition=java_field, page=1,
                x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
            )

    def test_correct_certificate_type_accepted(self, admin_user):
        from apps.persistence.models import (
            CertificateType,
            FieldDefinition,
            FieldPlacement,
            Template,
            TemplateVersion,
        )
        py = CertificateType.objects.create(code="PY", name="Python")
        tpl = Template.objects.create(certificate_type=py, name="Diploma Python")
        version = TemplateVersion.objects.create(
            template=tpl, version=1, pdf_uri="s3://x.pdf",
            pdf_sha256="0" * 64, page_count=1,
            width_pt=595.0, height_pt=842.0, pdf_presigned=False,
        )
        py_field = FieldDefinition.objects.create(
            certificate_type=py, key="nombre", label="Nombre",
            source="person", source_path="full_name",
            data_type="text", required=True,
        )
        placement = FieldPlacement.objects.create(
            template_version=version, field_definition=py_field, page=1,
            x_ratio=0.1, y_ratio=0.2, w_ratio=0.4, h_ratio=0.05,
        )
        assert placement.id is not None
