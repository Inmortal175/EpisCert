"""Recorre los casos de uso reales con el motor de D1 sobre SQLite local (T-293).

Se ejecuta en un proceso aparte (`test_d1_flows.py`): el esquema se crea con el motor de
SQLite y luego la conexión `default` pasa a `apps.persistence.d1`.

Uso: python -m tests.d1_flows <base.sqlite3>
Con `D1_GATEWAY_URL` los recorridos van a esa D1 (`make d1-flows`).
"""
import io
import os
import sqlite3
import sys
import traceback
from datetime import UTC, date, datetime

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.test_sqlite"

import django  # noqa: E402
from django.conf import settings  # noqa: E402

settings.DATABASES["default"]["NAME"] = sys.argv[1]
settings.ALLOWED_HOSTS = ["*"]
django.setup()

from django.core.management import call_command  # noqa: E402
from django.db import connections  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

STATE: dict = {}
FAILURES: list[str] = []


def load_into_gateway(url):
    """Copia a una D1 vacía el esquema y los datos que dejó `migrate`."""
    from apps.persistence.d1.transport import HttpTransport

    source = sqlite3.connect(sys.argv[1])
    objects = {
        kind: [
            row[0]
            for row in source.execute(
                "SELECT sql FROM sqlite_master WHERE type = ? AND sql IS NOT NULL "
                "AND name NOT LIKE 'sqlite_%' ORDER BY rootpage, name",
                [kind],
            )
        ]
        for kind in ("table", "index", "trigger")
    }
    data = [
        line.rstrip(";")
        for line in source.iterdump()
        if line.startswith("INSERT INTO") and not line.startswith('INSERT INTO "sqlite_')
    ]
    source.close()
    gateway = HttpTransport(url, timeout=120)
    for statement in objects["table"] + objects["index"]:
        gateway.query(statement, [])
    gateway.batch([(line, []) for line in ["PRAGMA defer_foreign_keys = true", *data]])
    for statement in objects["trigger"]:
        gateway.query(statement, [])


def use_d1_engine():
    connections["default"].close()
    connections.settings["default"]["ENGINE"] = "apps.persistence.d1"
    if url := os.environ.get("D1_GATEWAY_URL"):
        load_into_gateway(url)
        connections.settings["default"]["OPTIONS"] = {"gateway_url": url}
    del connections["default"]
    assert connections["default"].display_name == "Cloudflare D1"


def flow(function):
    name = function.__name__
    try:
        function()
        print(f"[OK] {name}")
    except Exception:  # noqa: BLE001 - se informa cada recorrido por separado
        FAILURES.append(name)
        print(f"[FALLA] {name}\n{traceback.format_exc(limit=-4)}")


def pdf_bytes() -> bytes:
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer, pagesize=(595, 842))
    page.drawString(50, 800, "FONDO")
    page.save()
    return buffer.getvalue()


def xlsx(rows) -> bytes:
    workbook = Workbook()
    workbook.active.append(["dni", "nombre"])
    for row in rows:
        workbook.active.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def certificate_types():
    from apps.application.certificate_type.service import CertificateTypeService

    first = CertificateTypeService().create(name="Curso")
    second = CertificateTypeService().create(name="Taller")
    assert first.code != second.code
    STATE["type"] = first


def template_publish_and_clone():
    from apps.application.template_version.service import TemplateVersionService
    from apps.persistence import models as m

    template = m.Template.objects.create(certificate_type=STATE["type"], name="T")
    service = TemplateVersionService()
    version = service.create_version(template.id, pdf_bytes())
    field = m.FieldDefinition.objects.create(
        certificate_type=STATE["type"], key="nombre", label="Nombre", source="person",
        source_path="full_name", data_type="text", required=True,
    )
    m.FieldDefinition.objects.create(
        certificate_type=STATE["type"], key="dni", label="DNI", source="person",
        source_path="dni", data_type="text", required=True,
    )
    box = {"page": 1, "x_ratio": 0.1, "y_ratio": 0.2, "w_ratio": 0.4, "h_ratio": 0.05}
    placement = m.FieldPlacement.objects.create(
        template_version=version, field_definition=field, **box
    )
    m.ParagraphFormat.objects.create(field_placement=placement)
    qr = m.Asset.objects.create(kind="qr", uri="mem://qr", sha256="0" * 64, mime="image/png")
    m.ImagePlacement.objects.create(
        template_version=version, asset=qr, page=1,
        x_ratio=0.7, y_ratio=0.7, w_ratio=0.2, h_ratio=0.15,
    )
    service.publish(version.id)
    clone = service.clone_version(template.id)
    assert m.FieldPlacement.objects.filter(template_version=clone).count() == 1
    service.publish(clone.id)
    service.activate(version.id)


def enrollment(name, rows):
    from apps.application.excel_ingestion.service import ExcelIngestionService
    from apps.persistence import models as m

    created = m.Enrollment.objects.create(
        certificate_type=STATE["type"], name=name, issue_date=date(2026, 12, 14)
    )
    report = ExcelIngestionService().ingest(
        enrollment=created, file_bytes=xlsx(rows), mapping={"A": "dni", "B": "nombre"}
    )
    return created, report


def excel_ingestion_with_a_repeated_dni():
    created, report = enrollment(
        "A", [["11111111", "Ana"], ["22222222", "Luis"], ["11111111", "Ana"]]
    )
    assert (report.ok_rows, report.skipped_rows) == (2, 1), report
    STATE["enrollment"] = created


def add_participant():
    from apps.application.enrollment.participant_service import ParticipantService

    created, _ = enrollment("B", [["33333333", "Eva"]])
    ParticipantService().add(created.id, {"dni": "44444444", "nombre": "Juan"})
    STATE["second"] = created


def mark_ready_and_issue_through_the_queue():
    from apps.application.enrollment.service import EnrollmentService
    from apps.application.issuance.service import IssuanceService
    from apps.persistence import models as m

    enrollment_id = STATE["enrollment"].id
    EnrollmentService().mark_ready(enrollment_id)
    assert IssuanceService().request_issue(enrollment_id).mode == "async"
    assert m.Certificate.objects.count() == 2
    assert m.Enrollment.objects.get(id=enrollment_id).status == "issued"


def revoke():
    from apps.application.revocation.service import RevocationService
    from apps.persistence import models as m

    RevocationService().revoke(m.Certificate.objects.first().id, "prueba")


def signers_and_signed_order():
    from apps.application.enrollment.service import EnrollmentService
    from apps.application.signing.service import IssuanceOrderService
    from apps.domain.exceptions import DomainError

    service = IssuanceOrderService()
    service.register_signer("55555555", "Firmante")
    try:
        service.register_signer("55555555", "Otro")
    except DomainError as exc:
        assert exc.code == "signer_already_registered", exc.code
    else:
        raise AssertionError("se aceptó un firmante repetido")
    EnrollmentService().mark_ready(STATE["second"].id)
    STATE["order"] = service.create_order(STATE["second"].id, [{"role": "Director"}] * 2)


def order_signatures():
    from apps.application.registry import get_repository
    from apps.domain.exceptions import DomainError

    orders = get_repository("issuance_order")
    signature = {
        "order_id": STATE["order"].id, "slot_number": 1, "signer_dni": "55555555",
        "pdf_uri": "mem://s", "pdf_sha256": "a" * 64, "certificate_serial": "1",
        "certificate_fingerprint": "a" * 64, "signed_at": datetime.now(UTC),
        "signed_at_source": "system", "revocation_checked_at": datetime.now(UTC),
        "revocation_method": "ocsp",
    }
    uow = get_repository("unit_of_work")
    with uow.atomic():
        orders.add_signature(**signature)
    for change, code in (
        ({}, "signature_slot_out_of_order"),
        ({"slot_number": 2}, "signer_already_signed"),
    ):
        try:
            with uow.atomic():
                orders.add_signature(**{**signature, **change})
        except DomainError as exc:
            assert exc.code == code, exc.code
        else:
            raise AssertionError(f"se esperaba {code}")


def direct_batch_and_repositories_outside_a_transaction():
    from apps.application.enrollment.service import EnrollmentService
    from apps.application.issuance.service import IssuanceService
    from apps.application.registry import get_repository

    get_repository("signer").add(dni="66666666", full_name="Sin transacción")
    created, _ = enrollment("C", [["77777777", "Rosa"], ["88888888", "Iván"]])
    EnrollmentService().mark_ready(created.id)
    result = IssuanceService().issue_batch(created.id)
    assert (result.issued, result.errors) == (2, 0), result


def lost_lease_and_immutability_are_rejected():
    from django.db import IntegrityError, OperationalError, connection, transaction

    from apps.persistence import models as m

    before = m.AuditLog.objects.count()
    try:
        with transaction.atomic():
            connection.acquire_lease("prueba:1")
            m.AuditLog.objects.create(entity_type="probe", action="lease")
            # Otra petición se queda con el bloqueo antes de confirmar.
            connection.connection.transport.query("UPDATE write_lease SET owner = 'otro'", [])
    except OperationalError as exc:
        assert "lease_lost" in str(exc), exc
    else:
        raise AssertionError("se confirmó sin el bloqueo")
    assert m.AuditLog.objects.count() == before
    try:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM audit_log")
    except IntegrityError as exc:
        assert "audit_log_immutable" in str(exc), exc
    else:
        raise AssertionError("se borró la auditoría")


def login_with_wrong_and_right_password():
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIClient

    get_user_model().objects.create_user(username="admin", password="clave-de-prueba-123")
    client = APIClient()
    body = {"username": "admin", "password": "mala"}
    assert client.post("/api/v1/auth/login", body, format="json").status_code == 401
    body["password"] = "clave-de-prueba-123"
    assert client.post("/api/v1/auth/login", body, format="json").status_code == 200
    assert client.post("/api/v1/auth/refresh", format="json").status_code == 200


def settings_participants_and_void():
    from apps.application.enrollment.participant_service import ParticipantService
    from apps.application.institution.service import InstitutionSettingsService
    from apps.application.signing.service import IssuanceOrderService
    from apps.persistence import models as m

    for name in ("Entidad de prueba", "Otra entidad"):  # primero inserta, luego actualiza
        InstitutionSettingsService().update(
            entity_name=name,
            pdf_author="Autor",
            certificate_email_subject="Asunto",
            certificate_email_body="Verifique: {verification_url}",
        )
    service = IssuanceOrderService()
    service.set_signed_order_required(True)
    service.set_signed_order_required(False)

    row = m.PersonEnrollment.objects.filter(
        enrollment=STATE["second"], status="pending"
    ).first()
    participants = ParticipantService()
    participants.update_person(row.person_id, full_name="Nombre Corregido")
    participants.update_row_data(STATE["second"].id, row.id, {"nombre": "x"})
    m.PersonEnrollment.objects.filter(id=row.id).update(status="error")
    participants.retry(STATE["second"].id, row.id)

    service.void(STATE["order"].id, "prueba")
    service.remove_signer("55555555")


def rerender_and_public_verification():
    from rest_framework.test import APIClient

    from apps.application.issuance.service import IssuanceService
    from apps.persistence import models as m

    certificate = m.Certificate.objects.select_related("verification_token").last()
    IssuanceService().rerender(certificate)
    client = APIClient()
    token = certificate.verification_token.token
    assert client.get(f"/api/v1/public/verify/{token}").status_code == 200


call_command("migrate", verbosity=0)
use_d1_engine()
for step in (
    certificate_types,
    template_publish_and_clone,
    excel_ingestion_with_a_repeated_dni,
    add_participant,
    mark_ready_and_issue_through_the_queue,
    revoke,
    signers_and_signed_order,
    order_signatures,
    settings_participants_and_void,
    rerender_and_public_verification,
    direct_batch_and_repositories_outside_a_transaction,
    lost_lease_and_immutability_are_rejected,
    login_with_wrong_and_right_password,
):
    flow(step)
print(f"{len(FAILURES)} recorridos fallidos: {FAILURES}")
sys.exit(1 if FAILURES else 0)
