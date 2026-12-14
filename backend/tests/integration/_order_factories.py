"""Promoción lista con participantes pendientes y plantilla publicada, para probar órdenes (RF-26)."""
from datetime import UTC, datetime

from apps.persistence.models import (
    CertificateType,
    Enrollment,
    EnrollmentBatch,
    Person,
    PersonEnrollment,
    Template,
    TemplateVersion,
)

PUBLISHED_AT = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def make_ready_enrollment(
    participants: int = 3,
    *,
    published: bool = True,
    code: str = "CURSO",
    ready: bool = True,
    dni_base: int = 70000000,
) -> Enrollment:
    certificate_type = CertificateType.objects.create(code=code, name="Curso de Ofimática")
    template = Template.objects.create(certificate_type=certificate_type, name="Plantilla")
    if published:
        TemplateVersion.objects.create(
            template=template,
            version=1,
            pdf_uri="s3://plantilla.pdf",
            pdf_sha256="ab" * 32,
            page_count=1,
            width_pt=595.0,
            height_pt=842.0,
            pdf_presigned=False,
            published_at=PUBLISHED_AT,
        )
    enrollment = Enrollment.objects.create(
        certificate_type=certificate_type,
        name="Promoción 2026-II",
        status="ready" if ready else "draft",
    )
    batch = EnrollmentBatch.objects.create(file_uri="s3://lote.xlsx", file_sha256="cd" * 32)
    for index in range(1, participants + 1):
        person = Person.objects.create(dni=f"{dni_base + index}", full_name=f"Participante {index}")
        PersonEnrollment.objects.create(
            enrollment=enrollment,
            person=person,
            batch=batch,
            source_row=index,
            status="pending",
            row_data={"nota": str(10 + index)},
        )
    return enrollment


def make_issuable_enrollment(participants: int = 3, *, code: str = "PY", dni_base: int = 70000000):
    """Promoción `ready` con plantilla publicada completa (campo + QR) lista para emitir de verdad."""
    from apps.persistence.models import (
        Asset,
        FieldDefinition,
        FieldPlacement,
        ImagePlacement,
        ParagraphFormat,
    )

    enrollment = make_ready_enrollment(
        participants, published=False, code=code, dni_base=dni_base
    )
    certificate_type = enrollment.certificate_type
    template = certificate_type.templates.first() if hasattr(certificate_type, "templates") else None
    if template is None:
        template = Template.objects.get(certificate_type=certificate_type)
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
        certificate_type=certificate_type,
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
    qr_asset = Asset.objects.create(
        kind="qr", uri="qr://placeholder", sha256="0" * 64, mime="image/png"
    )
    ImagePlacement.objects.create(
        template_version=version,
        asset=qr_asset,
        page=1,
        x_ratio=0.8,
        y_ratio=0.8,
        w_ratio=0.15,
        h_ratio=0.1,
    )
    version.publish()
    return enrollment
