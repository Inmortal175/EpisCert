from django.db import migrations

from apps.persistence.migration_operations import PostgresSQL

# INV-15: la orden de emisión conserva lo que se firmó. Solo puede anularse (una vez) y las
# firmas importadas son de solo inserción.
TRIGGER_SQL = """
CREATE OR REPLACE FUNCTION assert_issuance_order_immutable()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'issuance_order_immutable' USING ERRCODE = 'P0001';
    END IF;
    IF NEW.id IS DISTINCT FROM OLD.id
       OR NEW.enrollment_id IS DISTINCT FROM OLD.enrollment_id
       OR NEW.template_version_id IS DISTINCT FROM OLD.template_version_id
       OR NEW.template_version_sha256 IS DISTINCT FROM OLD.template_version_sha256
       OR NEW.code IS DISTINCT FROM OLD.code
       OR NEW.participants_count IS DISTINCT FROM OLD.participants_count
       OR NEW.data_root IS DISTINCT FROM OLD.data_root
       OR NEW.order_salt IS DISTINCT FROM OLD.order_salt
       OR NEW.required_signatures IS DISTINCT FROM OLD.required_signatures
       OR NEW.pdf_uri IS DISTINCT FROM OLD.pdf_uri
       OR NEW.pdf_sha256 IS DISTINCT FROM OLD.pdf_sha256
       OR (OLD.voided_at IS NOT NULL
           AND (NEW.voided_at IS DISTINCT FROM OLD.voided_at
                OR NEW.void_reason IS DISTINCT FROM OLD.void_reason))
    THEN
        RAISE EXCEPTION 'issuance_order_immutable' USING ERRCODE = 'P0001';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_issuance_order_immutable
BEFORE UPDATE OR DELETE ON issuance_order
FOR EACH ROW EXECUTE FUNCTION assert_issuance_order_immutable();

CREATE OR REPLACE FUNCTION assert_order_signature_immutable()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'order_signature_immutable' USING ERRCODE = 'P0001';
END;
$$;

CREATE TRIGGER trg_order_signature_immutable
BEFORE UPDATE OR DELETE ON order_signature
FOR EACH ROW EXECUTE FUNCTION assert_order_signature_immutable();
"""

REVERSE_SQL = """
DROP TRIGGER IF EXISTS trg_order_signature_immutable ON order_signature;
DROP FUNCTION IF EXISTS assert_order_signature_immutable();
DROP TRIGGER IF EXISTS trg_issuance_order_immutable ON issuance_order;
DROP FUNCTION IF EXISTS assert_issuance_order_immutable();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0020_signing_orders"),
    ]

    operations = [
        PostgresSQL(sql=TRIGGER_SQL, reverse_sql=REVERSE_SQL),
    ]
