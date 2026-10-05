"""Self-descriptive data snapshot stored in a Certificate (INV-08).

Pure module: no Django imports (ADR-013). The snapshot is the frozen
record of the values used to issue a certificate, so it can be
re-rendered identically years later.
"""
from typing import Any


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
        # TODO(iter-5): validate the result against
        # docs/spec/schemas/data_snapshot.schema.json before persisting.
        values: dict[str, Any] = {}
        values.update(person_data or {})
        values.update(row_data or {})
        values.update(system_fields or {})

        return {
            "template_version_id": str(template_version_id),
            "field_keys": list(field_keys or []),
            "system_fields": dict(system_fields or {}),
            "values": values,
        }
