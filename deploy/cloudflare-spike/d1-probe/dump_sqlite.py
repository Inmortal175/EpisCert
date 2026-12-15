"""Vuelca a JSON el esquema y datos de ejemplo que Django crea en SQLite (T-292).

Uso (en el contenedor `backend`): python dump_sqlite.py <salida.json>
"""
import json
import os
import sqlite3
import sys
import tempfile
from datetime import date

DATABASE = os.path.join(tempfile.mkdtemp(), "probe.sqlite3")
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.test_sqlite"

import django  # noqa: E402
from django.conf import settings  # noqa: E402

settings.DATABASES["default"]["NAME"] = DATABASE
django.setup()

from django.core.management import call_command  # noqa: E402
from django.utils import timezone  # noqa: E402

from apps.persistence import models as m  # noqa: E402
from apps.persistence.models.issuance_order import (  # noqa: E402
    IssuanceOrder,
    OrderLeaf,
    OrderSignature,
    OrderSlot,
)

HASH = "a" * 64


def seed():
    """Una fila en cada tabla protegida por un trigger."""
    ctype = m.CertificateType.objects.create(code="PY", name="PY")
    other = m.CertificateType.objects.create(code="JAVA", name="JAVA")
    template = m.Template.objects.create(certificate_type=ctype, name="T")
    version = m.TemplateVersion.objects.create(
        template=template, version=1, pdf_uri="s3://x.pdf", pdf_sha256=HASH,
        page_count=1, width_pt=595, height_pt=842,
    )
    field = m.FieldDefinition.objects.create(
        certificate_type=ctype, key="nombre", label="nombre", source="person",
        source_path="full_name", data_type="text", required=True,
    )
    box = {"page": 1, "x_ratio": 0.1, "y_ratio": 0.2, "w_ratio": 0.4, "h_ratio": 0.05}
    placement = m.FieldPlacement.objects.create(
        template_version=version, field_definition=field, **box
    )
    m.ParagraphFormat.objects.create(field_placement=placement)
    asset = m.Asset.objects.create(
        kind="signature", uri="s3://s.png", sha256=HASH, mime="image/png"
    )
    m.ImagePlacement.objects.create(template_version=version, asset=asset, **box)
    version.publish()
    # Borrador y campo de otro tipo, para comprobar INV-09 sin chocar con INV-01.
    m.TemplateVersion.objects.create(
        template=template, version=2, pdf_uri="s3://y.pdf", pdf_sha256=HASH,
        page_count=1, width_pt=595, height_pt=842,
    )
    m.FieldDefinition.objects.create(
        certificate_type=other, key="ajeno", label="ajeno", source="person",
        source_path="full_name", data_type="text", required=True,
    )

    person = m.Person.objects.create(dni="12345678", full_name="Persona de prueba")
    enrollment = m.Enrollment.objects.create(
        certificate_type=ctype, name="Promoción", issue_date=date(2026, 12, 14)
    )
    participant = m.PersonEnrollment.objects.create(
        enrollment=enrollment, person=person, source_row=1
    )
    signer = m.Signer.objects.create(dni="87654321", full_name="Firmante de prueba")
    order = IssuanceOrder.objects.create(
        enrollment=enrollment, template_version=version, template_version_sha256=HASH,
        code="ORD-1", participants_count=1, data_root=HASH, order_salt="b" * 32,
        required_signatures=1, pdf_uri="s3://o.pdf", pdf_sha256=HASH,
    )
    slot = OrderSlot.objects.create(order=order, number=1)
    OrderSignature.objects.create(
        order=order, slot=slot, signer=signer, pdf_uri="s3://f.pdf", pdf_sha256=HASH,
        certificate_serial="1", certificate_fingerprint=HASH, signed_at=timezone.now(),
        signed_at_source="system", revocation_checked_at=timezone.now(),
        revocation_method="ocsp",
    )
    OrderLeaf.objects.create(
        order=order, person_enrollment=participant, leaf_index=0, leaf_hash=HASH
    )
    m.EmailLog.objects.create(email="a@example.com", status="skipped")
    m.AuditLog.objects.create(entity_type="probe", action="seed")


def dump():
    connection = sqlite3.connect(DATABASE)
    objects = {
        kind: [
            row[0]
            for row in connection.execute(
                "SELECT sql FROM sqlite_master WHERE type = ? AND sql IS NOT NULL "
                "AND name NOT LIKE 'sqlite_%' ORDER BY rootpage, name",
                [kind],
            )
        ]
        for kind in ("table", "index", "trigger")
    }
    objects["data"] = [
        line.rstrip(";")
        for line in connection.iterdump()
        if line.startswith("INSERT INTO") and not line.startswith('INSERT INTO "sqlite_')
    ]
    connection.close()
    return objects


call_command("migrate", verbosity=0)
seed()
with open(sys.argv[1], "w", encoding="utf-8") as output:
    json.dump(dump(), output, ensure_ascii=False)
