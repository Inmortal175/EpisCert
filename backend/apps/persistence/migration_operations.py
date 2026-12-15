"""SQL de migraciones propio de un motor (RNF-47, ADR-029)."""
from django.db import migrations


class _VendorSQL(migrations.RunSQL):
    vendor = ""

    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        if schema_editor.connection.vendor == self.vendor:
            super().database_forwards(app_label, schema_editor, from_state, to_state)

    def database_backwards(self, app_label, schema_editor, from_state, to_state):
        if schema_editor.connection.vendor == self.vendor:
            super().database_backwards(app_label, schema_editor, from_state, to_state)


class PostgresSQL(_VendorSQL):
    vendor = "postgresql"


class SqliteSQL(_VendorSQL):
    vendor = "sqlite"
