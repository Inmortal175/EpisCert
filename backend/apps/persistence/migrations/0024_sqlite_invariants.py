"""Triggers de INV-01, INV-09, INV-14 e INV-15 para SQLite/D1 (RNF-47, ADR-029).

Equivalen a los PL/pgSQL de 0002, 0010, 0018, 0021 y 0023. Cada sentencia va por
separado en una lista para que Django no tenga que partir el cuerpo del trigger.
"""
from django.db import migrations

from apps.persistence.migration_operations import SqliteSQL

EVENTS = {"insert": ("NEW",), "update": ("OLD", "NEW"), "delete": ("OLD",)}


def _trigger(name, table, event, error, when=None):
    condition = f"WHEN {when} " if when else ""
    return (
        f"CREATE TRIGGER {name} BEFORE {event.upper()} ON {table} FOR EACH ROW "
        f"{condition}BEGIN SELECT RAISE(ABORT, '{error}'); END"
    )


def _published(table, row):
    if table == "paragraph_format":
        return (
            "EXISTS (SELECT 1 FROM field_placement fp JOIN template_version tv "
            "ON tv.id = fp.template_version_id WHERE fp.id = "
            f"{row}.field_placement_id AND tv.published_at IS NOT NULL)"
        )
    return (
        "EXISTS (SELECT 1 FROM template_version tv WHERE tv.id = "
        f"{row}.template_version_id AND tv.published_at IS NOT NULL)"
    )


WRONG_TYPE = (
    "(SELECT fd.certificate_type_id FROM field_definition fd "
    "WHERE fd.id = NEW.field_definition_id) IS NOT "
    "(SELECT t.certificate_type_id FROM template_version tv "
    "JOIN template t ON t.id = tv.template_id WHERE tv.id = NEW.template_version_id)"
)

ORDER_COLUMNS = (
    "id",
    "enrollment_id",
    "template_version_id",
    "template_version_sha256",
    "code",
    "participants_count",
    "data_root",
    "order_salt",
    "required_signatures",
    "pdf_uri",
    "pdf_sha256",
)

ORDER_CHANGED = " OR ".join(f"NEW.{c} IS NOT OLD.{c}" for c in ORDER_COLUMNS) + (
    " OR (OLD.voided_at IS NOT NULL AND (NEW.voided_at IS NOT OLD.voided_at "
    "OR NEW.void_reason IS NOT OLD.void_reason))"
)


def _statements():
    """Pares (nombre, sentencia CREATE TRIGGER)."""
    triggers = []
    for table in ("field_placement", "image_placement", "paragraph_format"):
        for event, rows in EVENTS.items():
            name = f"trg_{table}_immutable_{event}"
            when = " OR ".join(_published(table, row) for row in rows)
            triggers.append(
                (name, _trigger(name, table, event, "immutable_after_publish", when))
            )
    for event in ("insert", "update"):
        name = f"trg_field_placement_coherence_{event}"
        triggers.append(
            (name, _trigger(name, "field_placement", event, "field_definition_wrong_type",
                            WRONG_TYPE))
        )
    for table in ("email_log", "audit_log", "order_signature", "order_leaf"):
        for event in ("update", "delete"):
            name = f"trg_{table}_immutable_{event}"
            triggers.append((name, _trigger(name, table, event, f"{table}_immutable")))
    for event, when in (("update", ORDER_CHANGED), ("delete", None)):
        name = f"trg_issuance_order_immutable_{event}"
        triggers.append(
            (name, _trigger(name, "issuance_order", event, "issuance_order_immutable", when))
        )
    return triggers


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0023_order_leaf_immutability"),
    ]

    operations = [
        SqliteSQL(
            sql=[sql for _, sql in _statements()],
            reverse_sql=[f"DROP TRIGGER IF EXISTS {name}" for name, _ in _statements()],
        ),
    ]
