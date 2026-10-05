"""Unit tests for SnapshotBuilder (pure, no database)."""
import pytest

from apps.application.issuance.snapshot import SnapshotBuilder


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
