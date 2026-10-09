"""E2E manual: crea una plantilla con PDF real para probar el editor (Canva look).

    docker exec cert_backend python manage.py shell -c \
        "exec(open('scripts/e2e_seed_editor.py').read())"
"""
import hashlib
import uuid
from pathlib import Path

from apps.application.registry import get_repository
from apps.persistence.models import (
    CertificateType,
    FieldDefinition,
    FieldPlacement,
    ParagraphFormat,
    Template,
    TemplateVersion,
)

suffix = uuid.uuid4().hex[:8]
pdf_bytes = Path("/app/media/sample-e2e.pdf").read_bytes()
storage = get_repository("storage")
uri = storage.save(pdf_bytes, f"templates/e2e-{suffix}.pdf")

ctype = CertificateType.objects.create(
    code=f"EDT-{suffix}", name=f"Tipo Editor {suffix}", active=True
)
template = Template.objects.create(certificate_type=ctype, name=f"Plantilla Editor {suffix}")
version = TemplateVersion.objects.create(
    template=template,
    version=1,
    pdf_uri=uri,
    pdf_sha256=hashlib.sha256(pdf_bytes).hexdigest(),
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

print("template_id:", template.id)
print("version_id:", version.id)
print("editor_path:", f"/admin/templates/{template.id}/versions/{version.id}")
