"""RNF-47: en SQLite/D1 los invariantes siguen protegidos por la base de datos.

Django rehace una tabla de SQLite al alterarla y así pierde sus triggers: esta
prueba detecta una migración posterior que los borre.
"""
import pytest
from django.db import connection

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.rnf("RNF-47"),
    pytest.mark.skipif(connection.vendor != "sqlite", reason="solo SQLite/D1"),
]

EXPECTED = {
    "field_placement": {"insert", "update", "delete"},
    "image_placement": {"insert", "update", "delete"},
    "paragraph_format": {"insert", "update", "delete"},
    "email_log": {"update", "delete"},
    "audit_log": {"update", "delete"},
    "issuance_order": {"update", "delete"},
    "order_signature": {"update", "delete"},
    "order_leaf": {"update", "delete"},
}


@pytest.mark.parametrize("table", sorted(EXPECTED))
def test_triggers_protect_table(table):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'trigger' AND tbl_name = %s", [table]
        )
        definitions = [row[0].lower() for row in cursor.fetchall()]

    covered = {
        event
        for event in EXPECTED[table]
        if any(f"before {event} on {table}" in sql for sql in definitions)
    }
    assert covered == EXPECTED[table]
