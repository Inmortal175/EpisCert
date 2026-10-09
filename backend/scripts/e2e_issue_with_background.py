"""E2E manual: emite un certificado y verifica que conserve el fondo de la plantilla.

    docker exec cert_backend python manage.py shell -c \
        "exec(open('scripts/e2e_issue_with_background.py').read())"
"""
import hashlib
import io
import uuid
from pathlib import Path

from pypdf import PdfReader

from apps.application.issuance import IssuanceService
from apps.application.registry import get_repository
from apps.application.template_version import TemplateVersionService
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
pdf_bytes = Path("/app/media/sample-e2e.pdf").read_bytes()
storage = get_repository("storage")

ctype = CertificateType.objects.create(
    code=f"BG-{suffix}", name=f"Tipo BG {suffix}", active=True
)
template = Template.objects.create(certificate_type=ctype, name=f"Plantilla BG {suffix}")
version = TemplateVersion.objects.create(
    template=template,
    version=1,
    pdf_uri="memory://pending",
    pdf_sha256="0" * 64,
    page_count=1,
    width_pt=595.0,
    height_pt=842.0,
    pdf_presigned=False,
)
uri = storage.save(pdf_bytes, f"templates/bg-{suffix}.pdf")
version.pdf_uri = uri
version.pdf_sha256 = hashlib.sha256(pdf_bytes).hexdigest()
version.save(update_fields=["pdf_uri", "pdf_sha256"])

field = FieldDefinition.objects.create(
    certificate_type=ctype, key="nombre", label="Nombre", source="person",
    source_path="full_name", data_type="text", required=True,
)
placement = FieldPlacement.objects.create(
    template_version=version, field_definition=field, page=1,
    x_ratio=0.1, y_ratio=0.7, w_ratio=0.8, h_ratio=0.06,
)
ParagraphFormat.objects.create(field_placement=placement)
qr_asset = Asset.objects.create(
    kind="qr", uri="memory://qr.png", sha256="0" * 64, mime="image/png"
)
ImagePlacement.objects.create(
    template_version=version, asset=qr_asset, page=1,
    x_ratio=0.8, y_ratio=0.85, w_ratio=0.12, h_ratio=0.08,
)
TemplateVersionService().publish(version.id)

person, _ = Person.objects.get_or_create(
    dni="55555555", defaults={"full_name": "Persona Fondo E2E"}
)
enrollment = Enrollment.objects.create(
    certificate_type=ctype, name=f"Promo BG {suffix}", status="ready"
)
person_enrollment = PersonEnrollment.objects.create(
    enrollment=enrollment, person=person, source_row=1, status="pending",
    row_data={"nombre": person.full_name},
)

result = IssuanceService().issue_batch(enrollment.id)
certificate = Certificate.objects.get(person_enrollment=person_enrollment)
text = PdfReader(io.BytesIO(storage.get(certificate.pdf_uri))).pages[0].extract_text()

print("issued:", result.issued)
print("has_background:", "Certificado de prueba" in text)
print("has_nombre:", "Persona Fondo E2E" in text)
print("texto:", repr(text[:120]))
