from django.db import migrations

TRIGGER_SQL = """
CREATE OR REPLACE FUNCTION assert_email_log_immutable()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'email_log_immutable' USING ERRCODE = 'P0001';
END;
$$;

CREATE TRIGGER trg_email_log_immutable
BEFORE UPDATE OR DELETE ON email_log
FOR EACH ROW EXECUTE FUNCTION assert_email_log_immutable();
"""

REVERSE_SQL = """
DROP TRIGGER IF EXISTS trg_email_log_immutable ON email_log;
DROP FUNCTION IF EXISTS assert_email_log_immutable();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0009_emaillog"),
    ]

    operations = [
        migrations.RunSQL(sql=TRIGGER_SQL, reverse_sql=REVERSE_SQL),
    ]
