"""E2E manual: emite y revoca un certificado en la BD de desarrollo activa.

Docker está en ejecución; este script corre dentro del contenedor `cert_backend`
y usa exactamente los servicios de aplicación (no mocks):

    docker exec cert_backend python manage.py shell -c \
        "exec(open('scripts/e2e_issue_revoke.py').read())"

Deja evidencia persistente (Certificate + CertificateRevocation + AuditLog)
visible en el panel admin. Ideal para validar RF-09 y RF-13 en vivo.
"""
import uuid

from apps.application.issuance import IssuanceService
from apps.application.revocation import RevocationService
from apps.persistence.models import (
    Asset,
    Certificate,
    CertificateRevocation,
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
ctype = CertificateType.objects.create(
    code=f"E2E-{suffix}", name=f"Tipo E2E {suffix}", active=True
)
template = Template.objects.create(certificate_type=ctype, name=f"Plantilla {suffix}")
version = TemplateVersion.objects.create(
    template=template,
    version=1,
    pdf_uri="memory://e2e.pdf",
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

person = Person.objects.create(dni="99999999", full_name="Persona Prueba E2E")
enrollment = Enrollment.objects.create(
    certificate_type=ctype, name=f"Promo E2E {suffix}", status="ready"
)
person_enrollment = PersonEnrollment.objects.create(
    enrollment=enrollment,
    person=person,
    source_row=1,
    status="pending",
    row_data={"nombre": "Persona Prueba E2E"},
)

result = IssuanceService().issue_batch(enrollment.id)
certificate = Certificate.objects.get(person_enrollment=person_enrollment)
revocation = RevocationService().revoke(
    certificate.id, "Prueba E2E de revocación", actor="admin"
)

print("=== E2E emisión/revocación ===")
print(f"certificate_type_id : {ctype.id}")
print(f"template_version_id : {version.id}")
print(f"enrollment_id       : {enrollment.id}")
print(f"issued              : {result.issued} (errors={result.errors})")
print(f"certificate_id      : {certificate.id}")
print(f"certificate_code    : {certificate.data_snapshot['system_fields']['certificate_code']}")
print(f"pdf_sha256          : {certificate.pdf_sha256}")
print(f"revocation_id       : {revocation.id}")
print(f"revoked_by          : {revocation.revoked_by}")
print(f"certificates(total) : {Certificate.objects.count()}")
print(f"revocations(total)  : {CertificateRevocation.objects.count()}")
