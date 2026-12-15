"""Restricciones de formato sin `REGEXP`, que D1 no tiene (RNF-47, ADR-029).

Para cambiar una restricción, SQLite rehace la tabla y pierde sus triggers: hay que
recrear los de `issuance_order` y `order_leaf`, al aplicar y al revertir.
"""

from importlib import import_module

from django.db import migrations, models

from apps.persistence.constraints import CharsetLength
from apps.persistence.migration_operations import SqliteSQL

_statements = import_module("apps.persistence.migrations.0024_sqlite_invariants")._statements

TRIGGERS = [
    (name, sql)
    for name, sql in _statements()
    if name.startswith(("trg_issuance_order_", "trg_order_leaf_"))
]
CREATE = [sql for _, sql in TRIGGERS]
DROP = [f"DROP TRIGGER IF EXISTS {name}" for name, _ in TRIGGERS]


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0024_sqlite_invariants"),
    ]

    operations = [
        # Se revierte al final: repone los triggers tras deshacer las restricciones.
        SqliteSQL(sql=migrations.RunSQL.noop, reverse_sql=CREATE),
        migrations.RemoveConstraint(
            model_name="issuanceorder",
            name="ck_issuance_order_data_root",
        ),
        migrations.RemoveConstraint(
            model_name="issuanceorder",
            name="ck_issuance_order_salt",
        ),
        migrations.RemoveConstraint(
            model_name="orderleaf",
            name="ck_order_leaf_hash",
        ),
        migrations.RemoveConstraint(
            model_name="signer",
            name="ck_signer_dni_format",
        ),
        migrations.RemoveConstraint(
            model_name="signer",
            name="ck_signer_fingerprint_format",
        ),
        migrations.AddConstraint(
            model_name="issuanceorder",
            constraint=models.CheckConstraint(
                condition=CharsetLength("data_root", chars="0-9a-f", min_length=64),
                name="ck_issuance_order_data_root",
            ),
        ),
        migrations.AddConstraint(
            model_name="issuanceorder",
            constraint=models.CheckConstraint(
                condition=CharsetLength("order_salt", chars="0-9a-f", max_length=64, min_length=32),
                name="ck_issuance_order_salt",
            ),
        ),
        migrations.AddConstraint(
            model_name="orderleaf",
            constraint=models.CheckConstraint(
                condition=CharsetLength("leaf_hash", chars="0-9a-f", min_length=64),
                name="ck_order_leaf_hash",
            ),
        ),
        migrations.AddConstraint(
            model_name="signer",
            constraint=models.CheckConstraint(
                condition=CharsetLength("dni", chars="0-9", min_length=8),
                name="ck_signer_dni_format",
            ),
        ),
        migrations.AddConstraint(
            model_name="signer",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("certificate_fingerprint", ""),
                    CharsetLength("certificate_fingerprint", chars="0-9a-f", min_length=64),
                    _connector="OR",
                ),
                name="ck_signer_fingerprint_format",
            ),
        ),
        SqliteSQL(sql=CREATE, reverse_sql=DROP),
    ]
