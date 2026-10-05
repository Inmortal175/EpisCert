"""Template version application services (US-02, US-03)."""
from datetime import UTC, datetime
from typing import Any

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError
from apps.domain.validation import PlacementValidator


class TemplateVersionService:
    """Publish and clone template versions (RF-08, INV-01, ADR-007)."""

    def __init__(
        self,
        template_version_repository: Any | None = None,
        audit_log_repository: Any | None = None,
        placement_validator: PlacementValidator | None = None,
        unit_of_work: Any | None = None,
    ) -> None:
        self._template_versions = template_version_repository or get_repository(
            "template_version"
        )
        self._audit = audit_log_repository or get_repository("audit_log")
        self._validator = placement_validator or PlacementValidator()
        self._uow = unit_of_work or get_repository("unit_of_work")

    def publish(self, template_version_id: Any) -> Any:
        with self._uow.atomic():
            template_version = self._template_versions.get_for_update(template_version_id)
            if template_version is None:
                raise DomainError("not_found")
            if template_version.published_at is not None:
                raise DomainError("version_already_published")

            field_placements = self._template_versions.list_field_placements(
                template_version.id
            )
            if not field_placements:
                raise DomainError("template_has_no_placements")

            for placement in field_placements:
                self._validator.validate_bounds(placement)
                self._validator.validate_coherence(placement)
            for image in self._template_versions.list_image_placements(
                template_version.id
            ):
                self._validator.validate_bounds(image)

            # USE_TZ=True is required. See config/settings/base.py.
            now = datetime.now(UTC)
            self._template_versions.mark_published(template_version, now)
            self._audit.create(
                action="template_version_published",
                entity_type="TemplateVersion",
                entity_id=template_version.id,
                metadata={},
            )
            return template_version

    def clone_version(self, template_id: Any) -> Any:
        with self._uow.atomic():
            source = self._template_versions.get_published(template_id)
            if source is None:
                raise DomainError("no_published_version")

            # TODO(iter-5): replace pdf_uri/pdf_sha256 when a new PDF is
            # uploaded to the cloned version.
            target = self._template_versions.create(
                template_id=source.template_id,
                version=source.version + 1,
                pdf_uri=source.pdf_uri,
                pdf_sha256=source.pdf_sha256,
                page_count=source.page_count,
                width_pt=source.width_pt,
                height_pt=source.height_pt,
                pdf_presigned=source.pdf_presigned,
            )
            self._template_versions.clone_placements(source.id, target)
            self._audit.create(
                action="template_version_cloned",
                entity_type="TemplateVersion",
                entity_id=target.id,
                metadata={
                    "source_version_id": str(source.id),
                    "version": target.version,
                },
            )
            return target
