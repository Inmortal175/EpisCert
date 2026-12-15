"""Tablas de bloqueo temporal y guarda de lote para D1 (RNF-47, ADR-029)."""
from django.db import migrations

from apps.persistence.d1.lease import LEASE_SCHEMA
from apps.persistence.migration_operations import SqliteSQL


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0025_portable_format_checks"),
    ]

    operations = [
        SqliteSQL(
            sql=list(LEASE_SCHEMA),
            reverse_sql=["DROP TABLE write_lease", "DROP TABLE tx_guard"],
        ),
    ]
