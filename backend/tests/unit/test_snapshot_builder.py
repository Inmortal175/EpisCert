"""Unit tests for SnapshotBuilder (pure, no database)."""
import pytest

from apps.application.issuance.snapshot import SnapshotBuilder
from apps.domain.exceptions import DomainError


@pytest.mark.inv("INV-08")
def test_build_returns_required_keys():
    snapshot = SnapshotBuilder().build(
        person_data={"dni": "12345678", "full_name": "Juan Pérez"},
        row_data={"nota": "18"},
        system_fields={"issue_date": "2025-06-15", "certificate_code": "PY-2025-0001"},
        template_version_id="00000000-0000-0000-0000-000000000001",
        field_keys=["nombre", "nota", "issue_date"],
    )
    assert set(snapshot) == {
        "template_version_id",
        "field_keys",
        "system_fields",
        "values",
    }
    assert snapshot["template_version_id"] == "00000000-0000-0000-0000-000000000001"
    assert snapshot["field_keys"] == ["nombre", "nota", "issue_date"]
    assert snapshot["system_fields"] == {
        "issue_date": "2025-06-15",
        "certificate_code": "PY-2025-0001",
    }


@pytest.mark.inv("INV-08")
def test_values_merge_precedence_system_over_row_over_person():
    snapshot = SnapshotBuilder().build(
        person_data={"full_name": "from person", "email": "person@example.com"},
        row_data={"full_name": "from row", "nota": "18"},
        system_fields={"full_name": "from system", "issue_date": "2025-06-15"},
        template_version_id="tv-1",
        field_keys=["full_name", "nota", "issue_date"],
    )
    assert snapshot["values"]["full_name"] == "from system"
    assert snapshot["values"]["email"] == "person@example.com"
    assert snapshot["values"]["nota"] == "18"
    assert snapshot["values"]["issue_date"] == "2025-06-15"


@pytest.mark.inv("INV-08")
def test_field_keys_order_is_preserved():
    snapshot = SnapshotBuilder().build(
        template_version_id="tv-1",
        field_keys=["z_key", "a_key", "m_key"],
    )
    assert snapshot["field_keys"] == ["z_key", "a_key", "m_key"]


@pytest.mark.inv("INV-08")
def test_build_with_defaults_returns_empty_structures():
    snapshot = SnapshotBuilder().build(template_version_id="tv-1")
    assert snapshot["field_keys"] == []
    assert snapshot["system_fields"] == {}
    assert snapshot["values"] == {}
    assert snapshot["template_version_id"] == "tv-1"


@pytest.mark.inv("INV-08")
def test_validate_accepts_conforming_snapshot():
    builder = SnapshotBuilder()
    snapshot = builder.build(
        person_data={"full_name": "Juan Pérez"},
        system_fields={"issue_date": "2025-06-15", "certificate_code": "PY-2025-0001"},
        template_version_id="00000000-0000-0000-0000-000000000001",
        field_keys=["full_name", "issue_date"],
    )
    builder.validate(snapshot)  # no debe lanzar


@pytest.mark.inv("INV-08")
def test_validate_rejects_snapshot_without_system_fields():
    builder = SnapshotBuilder()
    snapshot = builder.build(
        template_version_id="00000000-0000-0000-0000-000000000001",
        field_keys=["full_name"],
    )
    with pytest.raises(DomainError, match="invalid_snapshot"):
        builder.validate(snapshot)


@pytest.mark.inv("INV-08")
def test_build_coerces_non_json_values():
    import datetime

    snapshot = SnapshotBuilder().build(
        row_data={"fecha": datetime.date(2026, 1, 2)},
        template_version_id="tv-1",
    )
    assert snapshot["values"]["fecha"] == "2026-01-02"


@pytest.mark.inv("INV-08")
def test_schema_is_packaged_with_the_application():
    """The schema must ship inside the app (not only under docs/).

    The production image copies only `apps/` and `config/`; relying on
    `docs/` would make issuance fail with `snapshot_schema_missing`.
    """
    from apps.application.issuance import snapshot as snapshot_module

    snapshot_module._schema_path.cache_clear()
    path = snapshot_module._schema_path()

    assert path is not None
    assert path.name == "data_snapshot.schema.json"
    assert "issuance" in path.parts
    assert "schemas" in path.parts


@pytest.mark.inv("INV-08")
def test_packaged_schema_matches_the_docs_source_of_truth():
    import json
    from pathlib import Path

    from apps.application.issuance import snapshot as snapshot_module

    snapshot_module._schema_path.cache_clear()
    packaged = snapshot_module._schema_path()
    assert packaged is not None

    docs = (
        Path(__file__).resolve().parents[3]
        / "docs"
        / "spec"
        / "schemas"
        / "data_snapshot.schema.json"
    )
    if docs.is_file():
        assert json.loads(packaged.read_text(encoding="utf-8")) == json.loads(
            docs.read_text(encoding="utf-8")
        )
