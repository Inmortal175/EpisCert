"""Self-descriptive data snapshot stored in a Certificate (INV-08).

Pure module: no Django imports (ADR-013). The snapshot is the frozen
record of the values used to issue a certificate, so it can be
re-rendered identically years later.
"""
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import jsonschema

from apps.domain.exceptions import DomainError

_SCHEMA_NAME = "data_snapshot.schema.json"
# The schema ships inside the application package so issuance works in the
# production image (which only copies `apps/` and `config/`). `docs/` remains
# the source of truth during development (drift guarded by a test).
_PACKAGED_SCHEMA = Path(__file__).resolve().parent / "schemas" / _SCHEMA_NAME
_SCHEMA_RELATIVE = Path("docs/spec/schemas") / _SCHEMA_NAME


@lru_cache(maxsize=1)
def _schema_path() -> Path | None:
    """Locate the data_snapshot JSON schema (packaged copy first)."""
    if _PACKAGED_SCHEMA.is_file():
        return _PACKAGED_SCHEMA
    for parent in Path(__file__).resolve().parents:
        candidate = parent / _SCHEMA_RELATIVE
        if candidate.is_file():
            return candidate
    return None


def _json_safe(value: Any) -> Any:
    """Coerce a value to a JSON primitive accepted by the schema."""
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if hasattr(value, "isoformat"):  # date / datetime
        return value.isoformat()
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return str(value)


class SnapshotBuilder:
    """Build the `data_snapshot` dict described by INV-08."""

    def build(
        self,
        *,
        person_data: dict[str, Any] | None = None,
        row_data: dict[str, Any] | None = None,
        system_fields: dict[str, Any] | None = None,
        template_version_id: Any = None,
        field_keys: list[str] | None = None,
    ) -> dict[str, Any]:
        """Return a self-descriptive snapshot.

        `values` merge precedence (lowest to highest):
        `person_data` < `row_data` < `system_fields`.
        """
        values: dict[str, Any] = {}
        values.update(person_data or {})
        values.update(row_data or {})
        values.update(system_fields or {})

        return {
            "template_version_id": str(template_version_id),
            "field_keys": list(field_keys or []),
            "system_fields": dict(system_fields or {}),
            "values": {key: _json_safe(value) for key, value in values.items()},
        }

    def validate(self, snapshot: dict[str, Any]) -> None:
        """Validate a snapshot against the official JSON schema (INV-08).

        Raise `DomainError("invalid_snapshot")` when the snapshot does not
        conform. Called right before persisting a Certificate.
        """
        path = _schema_path()
        if path is None:
            raise DomainError("snapshot_schema_missing")
        schema = json.loads(path.read_text(encoding="utf-8"))
        try:
            jsonschema.validate(instance=snapshot, schema=schema)
        except jsonschema.ValidationError as exc:
            raise DomainError("invalid_snapshot") from exc
