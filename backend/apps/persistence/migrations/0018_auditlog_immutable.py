"""INV-14: la auditoría no se actualiza ni se borra."""
from django.db import migrations

from apps.persistence.migration_operations import PostgresSQL

TRIGGER_SQL = """
CREATE OR REPLACE FUNCTION assert_audit_log_immutable()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'audit_log_immutable' USING ERRCODE = 'P0001';
END;
$$;

CREATE TRIGGER trg_audit_log_immutable
BEFORE UPDATE OR DELETE ON audit_log
FOR EACH ROW EXECUTE FUNCTION assert_audit_log_immutable();
"""

REVERSE_SQL = """
DROP TRIGGER IF EXISTS trg_audit_log_immutable ON audit_log;
DROP FUNCTION IF EXISTS assert_audit_log_immutable();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0017_institution_contact"),
    ]

    operations = [
        PostgresSQL(sql=TRIGGER_SQL, reverse_sql=REVERSE_SQL),
    ]
