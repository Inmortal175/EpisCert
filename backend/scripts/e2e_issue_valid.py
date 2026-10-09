"""E2E manual: emite un certificado VÁLIDO (sin revocar) en la BD de desarrollo.

    docker exec cert_backend python manage.py shell -c \
        "exec(open('scripts/e2e_issue_valid.py').read())"
"""
import os
import uuid

from django.conf import settings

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
dni = os.environ.get("E2E_DNI", "88888888")
ctype = CertificateType.objects.create(
    code=f"VAL-{suffix}", name=f"Tipo Valido {suffix}", active=True
)
template = Template.objects.create(certificate_type=ctype, name=f"Plantilla {suffix}")
version = TemplateVersion.objects.create(
    template=template,
    version=1,
    pdf_uri="memory://valid.pdf",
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
    dni=dni, defaults={"full_name": "Persona Valida E2E"}
)
enrollment = Enrollment.objects.create(
    certificate_type=ctype, name=f"Promo Valida {suffix}", status="ready"
)
person_enrollment = PersonEnrollment.objects.create(
    enrollment=enrollment,
    person=person,
    source_row=1,
    status="pending",
    row_data={"nombre": "Persona Valida E2E"},
)

result = IssuanceService().issue_batch(enrollment.id)
certificate = Certificate.objects.get(person_enrollment=person_enrollment)

print("=== E2E certificado válido (sin revocar) ===")
print(f"dni                 : {person.dni}")
print(f"full_name           : {person.full_name}")
print(f"issued              : {result.issued} (errors={result.errors})")
print(f"certificate_id      : {certificate.id}")
print(f"certificate_code    : {certificate.data_snapshot['system_fields']['certificate_code']}")
print(f"is_revoked          : {certificate.is_revoked}")
print(f"token               : {certificate.verification_token.token}")
print(f"public_base_url     : {settings.PUBLIC_BASE_URL}")
print(
    "qr_url              : "
    f"{settings.PUBLIC_BASE_URL}/verify/{certificate.verification_token.token}"
)
