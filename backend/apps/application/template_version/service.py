"""Template version application services (US-02, US-03, RF-06, RF-08)."""
import hashlib
import io
from datetime import UTC, datetime
from typing import Any

from pypdf import PdfReader

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError
from apps.domain.qr.generator import QrGenerator
from apps.domain.rendering import RenderingService
from apps.domain.rendering.qr_injector import inject_qr
from apps.domain.validation import PlacementValidator

PDF_MAGIC = b"%PDF-"
# RN-18.2: token de muestra del QR simulado de la vista previa.
PREVIEW_QR_TOKEN = "VISTA-PREVIA"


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
        qr_generator: Any | None = None,
        public_base_url: str | None = None,
    ) -> None:
        self._qr = qr_generator or QrGenerator()
        self._public_base_url = public_base_url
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
            # RN-08.4: publicar activa automáticamente la versión vigente.
            self._template_versions.set_active_version(
                template_version.template.certificate_type_id, template_version.id
            )
            self._audit.create(
                action="template_version_published",
                entity_type="TemplateVersion",
                entity_id=template_version.id,
                metadata={},
            )
            return template_version

    def activate(self, template_version_id: Any) -> Any:
        """Make an already published version the active one (rollback, RN-08.5).

        Does not create or duplicate versions; previously issued certificates
        keep their original `template_version`.
        """
        version = self._template_versions.get(template_version_id)
        if version is None:
            raise DomainError("not_found")
        if version.published_at is None:
            raise DomainError("version_not_published")
        with self._uow.atomic():
            self._template_versions.set_active_version(
                version.template.certificate_type_id, version.id
            )
            self._audit.create(
                action="template_version_activated",
                entity_type="TemplateVersion",
                entity_id=version.id,
                metadata={},
            )
        return version

    def clone_version(
        self,
        template_id: Any,
        pdf_bytes: bytes | None = None,
        pdf_presigned: bool | None = None,
    ) -> Any:
        with self._uow.atomic():
            source = self._template_versions.get_published(template_id)
            if source is None:
                raise DomainError("no_published_version")

            version_number = source.version + 1
            if pdf_bytes is not None:
                # Un PDF nuevo reemplaza al de la versión origen.
                if pdf_bytes[:5] != PDF_MAGIC:
                    raise DomainError("invalid_file_format")
                if self._pdf_has_javascript(pdf_bytes):
                    raise DomainError("pdf_has_javascript")
                page_count, width_pt, height_pt = self._pdf_dimensions(pdf_bytes)
                key = f"templates/{template_id}/v{version_number}.pdf"
                pdf_uri = self._storage.save(pdf_bytes, key)
                pdf_sha256 = hashlib.sha256(pdf_bytes).hexdigest()
                presigned = (
                    source.pdf_presigned if pdf_presigned is None else pdf_presigned
                )
            else:
                page_count = source.page_count
                width_pt = source.width_pt
                height_pt = source.height_pt
                pdf_uri = source.pdf_uri
                pdf_sha256 = source.pdf_sha256
                presigned = source.pdf_presigned

            target = self._template_versions.create(
                template_id=source.template_id,
                version=version_number,
                pdf_uri=pdf_uri,
                pdf_sha256=pdf_sha256,
                page_count=page_count,
                width_pt=width_pt,
                height_pt=height_pt,
                pdf_presigned=presigned,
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
        all_images = list(template_version.image_placements.all())
        image_placements = [image for image in all_images if image.asset.kind != "qr"]
        pdf_bytes = self._render_preview(
            template_version, snapshot, image_placements
        )
        qr_placement = next(
            (image for image in all_images if image.asset.kind == "qr"), None
        )
        if qr_placement is None:
            return pdf_bytes
        # RN-18.2: QR simulado con el mismo generador que la emisión.
        return inject_qr(
            pdf_bytes,
            self._qr.generate(f"{self._preview_base_url()}/verify/{PREVIEW_QR_TOKEN}"),
            qr_placement,
            template_version.width_pt,
            template_version.height_pt,
        )

    def _preview_base_url(self) -> str:
        if self._public_base_url is None:
            self._public_base_url = get_repository("public_base_url")
        return self._public_base_url

    def _render_preview(
        self,
        template_version: Any,
        snapshot: dict,
        image_placements: list,
    ) -> bytes:
        # La vista previa conserva el PDF subido como fondo (RN-06.9, US-02);
        # si el fondo no está disponible, degrada a la composición sin fondo.
        return self._rendering.render(
            template_version,
            snapshot,
            image_placements,
            with_background=self._background_available(template_version.pdf_uri),
        )

    def _background_available(self, pdf_uri: str) -> bool:
        try:
            return self._storage.exists(pdf_uri)
        except DomainError:
            return False

    @staticmethod
    def _pdf_dimensions(pdf_bytes: bytes) -> tuple[int, float, float]:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        page = reader.pages[0]
        return len(reader.pages), float(page.mediabox.width), float(page.mediabox.height)

    @staticmethod
    def _pdf_has_javascript(pdf_bytes: bytes) -> bool:
        """Detect embedded JavaScript without false positives (RN-06.5).

        A naive substring scan for `/JS` rejects legitimate PDFs whose
        (possibly compressed) streams happen to contain those bytes. We
        inspect the PDF object model instead: catalog `/Names`, `/OpenAction`,
        `/AA`, AcroForm fields and page/annotation actions. The literal
        `/JavaScript` is still treated as an explicit indicator.
        """
        if b"/JavaScript" in pdf_bytes:
            return True
        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
            root = reader.trailer.get("/Root")
            if root is None:
                return False
            root = root.get_object() if hasattr(root, "get_object") else root
            if TemplateVersionService._has_js_names(root):
                return True
            if TemplateVersionService._has_js_action(root.get("/OpenAction")):
                return True
            if TemplateVersionService._has_js_action(root.get("/AA")):
                return True
            acro = root.get("/AcroForm")
            if acro is not None:
                acro = acro.get_object() if hasattr(acro, "get_object") else acro
                for field in acro.get("/Fields", []) or []:
                    if TemplateVersionService._has_js_action(field):
                        return True
            for page in reader.pages:
                if TemplateVersionService._has_js_action(page.get("/AA")):
                    return True
                for annot in page.get("/Annots", []) or []:
                    if TemplateVersionService._has_js_action(annot):
                        return True
        except Exception:  # PDF malformado: rechazar por seguridad
            return True
        return False

    @staticmethod
    def _has_js_names(root) -> bool:
        names = root.get("/Names")
        if names is None:
            return False
        names = names.get_object() if hasattr(names, "get_object") else names
        return "/JavaScript" in names

    @staticmethod
    def _has_js_action(obj, depth: int = 0) -> bool:
        if obj is None or depth > 8:
            return False
        while hasattr(obj, "get_object"):
            obj = obj.get_object()
        if isinstance(obj, dict):
            if obj.get("/S") == "/JavaScript" or "/JS" in obj:
                return True
            for key in ("/Next", "/A", "/OpenAction", "/AA"):
                if key in obj and TemplateVersionService._has_js_action(
                    obj.get(key), depth + 1
                ):
                    return True
        elif isinstance(obj, (list, tuple)):
            return any(
                TemplateVersionService._has_js_action(item, depth + 1)
                for item in obj
            )
        return False
