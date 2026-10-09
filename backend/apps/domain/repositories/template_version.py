from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class TemplateVersionRepository(Protocol):
    def get_for_update(self, template_version_id: Any) -> Any | None:
        """Return the TemplateVersion locked with SELECT ... FOR UPDATE (ADR-007)."""
        ...

    def get(self, template_version_id: Any) -> Any | None:
        """Return the TemplateVersion by id, or None."""
        ...

    def list_by_template(self, template_id: Any) -> list[Any]:
        """Return the versions of a Template (newest first)."""
        ...

    def last_version_number(self, template_id: Any) -> int:
        """Return the highest version number of a Template (0 if none)."""
        ...

    def delete(self, template_version: Any) -> None:
        """Delete a draft TemplateVersion."""
        ...

    def get_published(self, template_id: Any) -> Any | None:
        """Return the latest published TemplateVersion of a Template, or None."""
        ...

    def get_published_for_certificate_type(self, certificate_type_id: Any) -> Any | None:
        """Return the active published TemplateVersion for a CertificateType.

        Prefers the explicit `active_version` of the type; falls back to the
        highest published version (RN-08.4/5).
        """
        ...

    def set_active_version(
        self, certificate_type_id: Any, template_version_id: Any
    ) -> None:
        """Mark a published version as the active one for a CertificateType."""
        ...

    def exists_published_for_certificate_type(self, certificate_type_id: Any) -> bool:
        """Return True if a published TemplateVersion exists for a type."""
        ...

    def create(
        self,
        *,
        template_id: Any,
        version: int,
        pdf_uri: str,
        pdf_sha256: str,
        page_count: int,
        width_pt: Any,
        height_pt: Any,
        pdf_presigned: bool,
    ) -> Any:
        """Persist and return a new draft TemplateVersion."""
        ...

    def mark_published(self, template_version: Any, when: Any) -> None:
        """Set published_at, making the version immutable (INV-01)."""
        ...

    def list_field_placements(self, template_version_id: Any) -> list[Any]:
        """Return the FieldPlacements of a version (with field/template loaded)."""
        ...

    def list_image_placements(self, template_version_id: Any) -> list[Any]:
        """Return the ImagePlacements of a version."""
        ...

    def clone_placements(self, source_version_id: Any, target_version: Any) -> None:
        """Deep-copy FieldPlacements (+ParagraphFormat) and ImagePlacements."""
        ...
