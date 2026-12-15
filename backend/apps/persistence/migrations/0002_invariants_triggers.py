from django.db import migrations

from apps.persistence.migration_operations import PostgresSQL

TRIGGER_SQL = """
CREATE OR REPLACE FUNCTION template_version_is_published(p_tv_id uuid)
RETURNS boolean
LANGUAGE sql
STABLE
AS $$
    SELECT EXISTS (
        SELECT 1 FROM template_version
        WHERE id = p_tv_id AND published_at IS NOT NULL
    );
$$;

CREATE OR REPLACE FUNCTION assert_placement_immutable()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    v_new_tv uuid;
    v_old_tv uuid;
BEGIN
    IF TG_TABLE_NAME = 'paragraph_format' THEN
        IF TG_OP <> 'INSERT' THEN
            SELECT fp.template_version_id INTO v_old_tv
            FROM field_placement fp
            WHERE fp.id = OLD.field_placement_id;
        END IF;
        IF TG_OP <> 'DELETE' THEN
            SELECT fp.template_version_id INTO v_new_tv
            FROM field_placement fp
            WHERE fp.id = NEW.field_placement_id;
        END IF;
    ELSE
        IF TG_OP <> 'INSERT' THEN
            v_old_tv := OLD.template_version_id;
        END IF;
        IF TG_OP <> 'DELETE' THEN
            v_new_tv := NEW.template_version_id;
        END IF;
    END IF;

    IF (v_new_tv IS NOT NULL AND template_version_is_published(v_new_tv))
       OR (v_old_tv IS NOT NULL AND template_version_is_published(v_old_tv)) THEN
        RAISE EXCEPTION 'immutable_after_publish' USING ERRCODE = 'P0001';
    END IF;

    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION assert_placement_coherence()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    v_field_type uuid;
    v_template_type uuid;
BEGIN
    SELECT fd.certificate_type_id INTO v_field_type
    FROM field_definition fd
    WHERE fd.id = NEW.field_definition_id;

    SELECT t.certificate_type_id INTO v_template_type
    FROM template_version tv
    JOIN template t ON t.id = tv.template_id
    WHERE tv.id = NEW.template_version_id;

    IF v_field_type IS DISTINCT FROM v_template_type THEN
        RAISE EXCEPTION 'field_definition_wrong_type' USING ERRCODE = 'P0001';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_field_placement_immutable
BEFORE INSERT OR UPDATE OR DELETE ON field_placement
FOR EACH ROW EXECUTE FUNCTION assert_placement_immutable();

CREATE TRIGGER trg_image_placement_immutable
BEFORE INSERT OR UPDATE OR DELETE ON image_placement
FOR EACH ROW EXECUTE FUNCTION assert_placement_immutable();

CREATE TRIGGER trg_paragraph_format_immutable
BEFORE INSERT OR UPDATE OR DELETE ON paragraph_format
FOR EACH ROW EXECUTE FUNCTION assert_placement_immutable();

CREATE TRIGGER trg_field_placement_coherence
BEFORE INSERT OR UPDATE ON field_placement
FOR EACH ROW EXECUTE FUNCTION assert_placement_coherence();
"""

REVERSE_SQL = """
DROP TRIGGER IF EXISTS trg_field_placement_coherence ON field_placement;
DROP TRIGGER IF EXISTS trg_paragraph_format_immutable ON paragraph_format;
DROP TRIGGER IF EXISTS trg_image_placement_immutable ON image_placement;
DROP TRIGGER IF EXISTS trg_field_placement_immutable ON field_placement;
DROP FUNCTION IF EXISTS assert_placement_coherence();
DROP FUNCTION IF EXISTS assert_placement_immutable();
DROP FUNCTION IF EXISTS template_version_is_published(uuid);
"""


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0001_initial"),
    ]

    operations = [
        PostgresSQL(sql=TRIGGER_SQL, reverse_sql=REVERSE_SQL),
    ]
