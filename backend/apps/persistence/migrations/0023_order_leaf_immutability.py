from django.db import migrations

from apps.persistence.migration_operations import PostgresSQL

# INV-15: las hojas comprometidas de una orden no se modifican ni se borran.
TRIGGER_SQL = """
CREATE OR REPLACE FUNCTION assert_order_leaf_immutable()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'order_leaf_immutable' USING ERRCODE = 'P0001';
END;
$$;

CREATE TRIGGER trg_order_leaf_immutable
BEFORE UPDATE OR DELETE ON order_leaf
FOR EACH ROW EXECUTE FUNCTION assert_order_leaf_immutable();
"""

REVERSE_SQL = """
DROP TRIGGER IF EXISTS trg_order_leaf_immutable ON order_leaf;
DROP FUNCTION IF EXISTS assert_order_leaf_immutable();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0022_order_leaf"),
    ]

    operations = [
        PostgresSQL(sql=TRIGGER_SQL, reverse_sql=REVERSE_SQL),
    ]
