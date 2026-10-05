"""Template version application services (US-02, US-03, RF-06, RF-08)."""
import hashlib
import io
from datetime import UTC, datetime
from typing import Any

from pypdf import PdfReader

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError
from apps.domain.rendering import RenderingService
from apps.domain.validation import PlacementValidator

PDF_MAGIC = b"%PDF-"


class TemplateVersionService:
    """Publish, clone, create and preview template versions."""

    def __init__(
        self,
        template_version_repository: Any | None = None,
        template_repository: Any | None = None,
        audit_log_repository: Any | None = None,
        placement_validator: PlacementValidator | None = None,
        unit_of_work: Any | None = None,
        storage: Any | None = None,
        rendering_service: Any | None = None,
    ) -> None:
        self._template_versions = template_version_repository or get_repository(
            "template_version"
        )
        self._templates = template_repository or get_repository("template")
        self._audit = audit_log_repository or get_repository("audit_log")
        self._validator = placement_validator or PlacementValidator()
        self._uow = unit_of_work or get_repository("unit_of_work")
        self._storage = storage or get_repository("storage")
        self._rendering = rendering_service or RenderingService(
            asset_loader=self._storage.get
        )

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

    def create_version(
        self, template_id: Any, pdf_bytes: bytes, pdf_presigned: bool = False
    ) -> Any:
        if pdf_bytes[:5] != PDF_MAGIC:
            raise DomainError("invalid_file_format")
        if self._pdf_has_javascript(pdf_bytes):
            raise DomainError("pdf_has_javascript")
        page_count, width_pt, height_pt = self._pdf_dimensions(pdf_bytes)

        template = self._templates.get(template_id)
        if template is None:
            raise DomainError("not_found")

        with self._uow.atomic():
            version_number = self._template_versions.last_version_number(template_id) + 1
            key = f"templates/{template_id}/v{version_number}.pdf"
            pdf_uri = self._storage.save(pdf_bytes, key)
            return self._template_versions.create(
                template_id=template_id,
                version=version_number,
                pdf_uri=pdf_uri,
                pdf_sha256=hashlib.sha256(pdf_bytes).hexdigest(),
                page_count=page_count,
                width_pt=width_pt,
                height_pt=height_pt,
                pdf_presigned=pdf_presigned,
            )

    def preview(self, template_version_id: Any, sample_data: dict | None = None) -> bytes:
        template_version = self._template_versions.get(template_version_id)
        if template_version is None:
            raise DomainError("not_found")
        snapshot = {"values": sample_data or {}}
        image_placements = [
            image
            for image in template_version.image_placements.all()
            if image.asset.kind != "qr"
        ]
        return self._rendering.render(template_version, snapshot, image_placements)

    @staticmethod
    def _pdf_dimensions(pdf_bytes: bytes) -> tuple[int, float, float]:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        page = reader.pages[0]
        return len(reader.pages), float(page.mediabox.width), float(page.mediabox.height)

    @staticmethod
    def _pdf_has_javascript(pdf_bytes: bytes) -> bool:
        if b"/JavaScript" in pdf_bytes or b"/JS" in pdf_bytes:
            return True
        reader = PdfReader(io.BytesIO(pdf_bytes))
        root = reader.trailer.get("/Root", {})
        if "/OpenAction" in root or "/AA" in root:
            return True
        return any("/AA" in page or "/JS" in page for page in reader.pages)
