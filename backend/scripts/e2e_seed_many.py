"""E2E manual: crea varios certificados para un DNI (demo de paginación).

    docker exec cert_backend python manage.py shell -c \
        "exec(open('scripts/e2e_seed_many.py').read())"
"""
import os
import uuid

from apps.application.issuance import IssuanceService
from apps.persistence.models import (
    Asset,
    Certificate,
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

suffix = uuid.uuid4().hex[:8]
dni = os.environ.get("E2E_DNI", "66666666")
count = int(os.environ.get("E2E_COUNT", "12"))

ctype = CertificateType.objects.create(
    code=f"MANY-{suffix}", name=f"Tipo Many {suffix}", active=True
)
template = Template.objects.create(certificate_type=ctype, name=f"Plantilla {suffix}")
version = TemplateVersion.objects.create(
    template=template,
    version=1,
    pdf_uri="memory://many.pdf",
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
    y_ratio=0.4,
    w_ratio=0.8,
    h_ratio=0.06,
)
ParagraphFormat.objects.create(field_placement=placement)
qr_asset = Asset.objects.create(
    kind="qr", uri="memory://qr.png", sha256="0" * 64, mime="image/png"
)
ImagePlacement.objects.create(
    template_version=version,
    asset=qr_asset,
    page=1,
    x_ratio=0.8,
    y_ratio=0.85,
    w_ratio=0.12,
    h_ratio=0.08,
)
version.publish()

person, _ = Person.objects.get_or_create(
    dni=dni, defaults={"full_name": "Persona Many E2E"}
)
for index in range(count):
    enrollment = Enrollment.objects.create(
        certificate_type=ctype, name=f"Promo Many {suffix}-{index}", status="ready"
    )
    PersonEnrollment.objects.create(
        enrollment=enrollment,
        person=person,
        source_row=1,
        status="pending",
        row_data={"nombre": person.full_name},
    )
    IssuanceService().issue_batch(enrollment.id)

total = Certificate.objects.filter(person_enrollment__person=person).count()
print(f"certificados para dni={dni}: {total}")
