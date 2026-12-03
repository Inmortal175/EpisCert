"""Issuance service (INV-06, RF-09).

Complete phase-1 issuance: snapshot, deterministic render, QR injection,
storage and persistence. No Django imports: persistence and storage are
reached through repository ports resolved from the registry (ADR-013).
"""
import hashlib
import logging
from datetime import UTC, date, datetime
from typing import Any

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError
from apps.domain.qr.generator import QrGenerator
from apps.domain.qr.token import generate_token
from apps.domain.rendering import RenderingService
from apps.domain.rendering.qr_injector import inject_qr

from .batch import BatchResult
from .snapshot import SnapshotBuilder

logger = logging.getLogger(__name__)


class IssuanceService:
    """Issue a certificate for a PersonEnrollment (idempotent, INV-06)."""

    def __init__(
        self,
        certificate_repository: Any | None = None,
        token_repository: Any | None = None,
        person_enrollment_repository: Any | None = None,
        enrollment_repository: Any | None = None,
        template_version_repository: Any | None = None,
        unit_of_work: Any | None = None,
        snapshot_builder: SnapshotBuilder | None = None,
        token_generator: Any | None = None,
        rendering_service: Any | None = None,
        qr_generator: Any | None = None,
        storage: Any | None = None,
        audit_log_repository: Any | None = None,
        public_base_url: str | None = None,
        institution_repository: Any | None = None,
    ) -> None:
        self._certificates = certificate_repository or get_repository("certificate")
        self._tokens = token_repository or get_repository("verification_token")
        self._person_enrollments = person_enrollment_repository or get_repository(
            "person_enrollment"
        )
        self._enrollments = enrollment_repository or get_repository("enrollment")
        self._template_versions = template_version_repository or get_repository(
            "template_version"
        )
        self._uow = unit_of_work or get_repository("unit_of_work")
        self._snapshot_builder = snapshot_builder or SnapshotBuilder()
        self._token_generator = token_generator or generate_token
        self._storage = storage or get_repository("storage")
        self._rendering = rendering_service or RenderingService(
            asset_loader=self._storage.get
        )
        self._qr = qr_generator or QrGenerator()
        self._audit = audit_log_repository or get_repository("audit_log")
        self._public_base_url = public_base_url or get_repository("public_base_url")
        self._institution = institution_repository or get_repository("institution_settings")

    def issue(self, person_enrollment: Any, template_version: Any) -> Any:
        enrollment = person_enrollment.enrollment
        if enrollment.status != "issuing":
            raise DomainError("enrollment_not_issuing")
        if template_version.published_at is None:
            raise DomainError("template_not_published")

        existing = self._certificates.get_by_person_enrollment(person_enrollment.id)
        if existing is not None:
            return existing

        try:
            with self._uow.atomic():
                return self._render_and_persist(person_enrollment, template_version)
        except Exception as exc:  # noqa: BLE001 - isolate per-row failures (RN-09.6)
            logger.exception(
                "issuance failed for person_enrollment %s", person_enrollment.id
            )
            self._mark_failure(person_enrollment, exc)
            raise

    def issue_batch(self, enrollment_id: Any) -> BatchResult:
        # RN-09.7: todo el lote (incluido el SELECT ... FOR UPDATE) corre en una
        # única transacción; si no, tomar el lock falla en producción
        # (autocommit) y las transiciones de estado no son atómicas.
        with self._uow.atomic():
            enrollment = self._enrollments.get_for_update(enrollment_id)
            if enrollment is None:
                raise DomainError("not_found")
            if enrollment.status != "ready":
                raise DomainError("enrollment_not_ready")

            template_version = (
                self._template_versions.get_published_for_certificate_type(
                    enrollment.certificate_type_id
                )
            )
            if template_version is None:
                raise DomainError("no_published_template")

            self._enrollments.set_status(enrollment, "issuing")
            pending = self._person_enrollments.list_pending(enrollment_id)

            issued = errors = skipped = 0
            error_details: list[dict] = []
            for person_enrollment in pending:
                if self._certificates.get_by_person_enrollment(person_enrollment.id):
                    skipped += 1
                    continue
                try:
                    self.issue(person_enrollment, template_version)
                    issued += 1
                except Exception as exc:  # noqa: BLE001 - isolate per-row failures
                    errors += 1
                    error_details.append(
                        {
                            "person_enrollment_id": str(person_enrollment.id),
                            "error_code": getattr(exc, "code", "error"),
                            "error_message": str(exc),
                        }
                    )

            self._enrollments.set_status(enrollment, "issued")
            self._audit.create(
                action="enrollment_issued",
                entity_type="Enrollment",
                entity_id=enrollment.id,
                metadata={"issued": issued, "errors": errors, "skipped": skipped},
            )
            return BatchResult(
                enrollment_id=enrollment.id,
                issued=issued,
                errors=errors,
                skipped=skipped,
                error_details=error_details,
            )

    def rerender(self, certificate: Any) -> Any:
        """Regenerate the PDF of an existing certificate (maintenance, RF-09).

        Rebuilds the PDF from the stored `data_snapshot` and the certificate's
        `template_version` (now including the template background), reusing the
        same `VerificationToken`, and updates `pdf_uri`/`pdf_sha256`. Keeps the
        pipeline consistent for certificates issued before RN-09.9.
        """
        with self._uow.atomic():
            template_version = certificate.template_version
            snapshot = certificate.data_snapshot
            image_placements = self._render_image_placements(template_version)
            pdf_bytes = self._render_pdf(
                template_version, snapshot, image_placements
            )
            token = certificate.verification_token.token
            qr_png = self._qr.generate(f"{self._public_base_url}/verify/{token}")
            qr_placement = self._qr_placement(template_version)
            final_bytes = inject_qr(
                pdf_bytes,
                qr_png,
                qr_placement,
                template_version.width_pt,
                template_version.height_pt,
                metadata=self._pdf_metadata(),
            )
            pdf_sha256 = hashlib.sha256(final_bytes).hexdigest()
            pdf_uri = self._storage.save(
                final_bytes,
                f"certificates/{certificate.person_enrollment_id}.pdf",
            )
            certificate.pdf_uri = pdf_uri
            certificate.pdf_sha256 = pdf_sha256
            certificate.save(update_fields=["pdf_uri", "pdf_sha256"])
            self._audit.create(
                action="certificate_rerendered",
                entity_type="Certificate",
                entity_id=certificate.id,
                metadata={},
            )
            return certificate

    def _render_and_persist(self, person_enrollment: Any, template_version: Any) -> Any:
        snapshot = self._build_snapshot(person_enrollment, template_version)
        image_placements = self._render_image_placements(template_version)
        pdf_bytes = self._render_pdf(
            template_version, snapshot, image_placements
        )

        token = self._token_generator()
        qr_url = f"{self._public_base_url}/verify/{token}"
        qr_png = self._qr.generate(qr_url)
        qr_placement = self._qr_placement(template_version)
        final_bytes = inject_qr(
            pdf_bytes,
            qr_png,
            qr_placement,
            template_version.width_pt,
            template_version.height_pt,
            metadata=self._pdf_metadata(),
        )
        pdf_sha256 = hashlib.sha256(final_bytes).hexdigest()

        pdf_uri = self._storage.save(
            final_bytes, f"certificates/{person_enrollment.id}.pdf"
        )
        certificate = self._certificates.create(
            person_enrollment=person_enrollment,
            template_version=template_version,
            data_snapshot=snapshot,
            pdf_uri=pdf_uri,
            pdf_sha256=pdf_sha256,
            issued_at=datetime.now(UTC),
        )
        self._tokens.create(certificate=certificate, token=token)
        self._person_enrollments.mark_issued(person_enrollment)
        self._audit.create(
            action="certificate_issued",
            entity_type="Certificate",
            entity_id=certificate.id,
            metadata={},
        )
        return certificate

    def _mark_failure(self, person_enrollment: Any, exc: Exception) -> None:
        with self._uow.atomic():
            self._person_enrollments.mark_error(person_enrollment, str(exc))
            self._audit.create(
                action="issuance_failed",
                entity_type="PersonEnrollment",
                entity_id=person_enrollment.id,
                metadata={"error": str(exc)},
            )

    def _build_snapshot(self, person_enrollment: Any, template_version: Any) -> dict:
        person = person_enrollment.person
        row_data = person_enrollment.row_data or {}
        field_keys = sorted(row_data.keys()) or ["certificate_code"]
        system_fields = {
            "issue_date": self._issue_date(person_enrollment).isoformat(),
            "certificate_code": self._certificate_code(person_enrollment),
        }
        snapshot = self._snapshot_builder.build(
            person_data={
                "dni": person.dni,
                "full_name": person.full_name,
                "email": person.email,
            },
            row_data=row_data,
            system_fields=system_fields,
            template_version_id=template_version.id,
            field_keys=field_keys,
        )
        self._snapshot_builder.validate(snapshot)
        return snapshot

    def _render_pdf(
        self, template_version: Any, snapshot: dict, image_placements: list
    ) -> bytes:
        # RN-09.9: el certificado conserva el PDF de plantilla como fondo
        # cuando está disponible; si no, se compone sin fondo.
        return self._rendering.render(
            template_version,
            snapshot,
            image_placements,
            with_background=self._background_available(template_version.pdf_uri),
            metadata=self._pdf_metadata(),
        )

    def _pdf_metadata(self):
        """Autor y productor del PDF según la identidad institucional (RF-25, RN-25.8)."""
        return self._institution.get().pdf_metadata()

    def _background_available(self, pdf_uri: str) -> bool:
        try:
            return self._storage.exists(pdf_uri)
        except DomainError:
            return False

    @staticmethod
    def _render_image_placements(template_version: Any) -> list:
        return [
            image
            for image in template_version.image_placements.all()
            if image.asset.kind != "qr"
            and not (
                template_version.pdf_presigned and image.only_if_presigned_false
            )
        ]

    @staticmethod
    def _qr_placement(template_version: Any) -> Any:
        for image in template_version.image_placements.all():
            if image.asset.kind == "qr":
                return image
        raise DomainError("no_qr_placement")

    @staticmethod
    def _issue_date(person_enrollment: Any) -> date:
        return person_enrollment.enrollment.issue_date or date.today()

    @staticmethod
    def _certificate_code(person_enrollment: Any) -> str:
        code = person_enrollment.enrollment.certificate_type.code
        year = (person_enrollment.enrollment.issue_date or date.today()).year
        return f"{code}-{year}-{str(person_enrollment.id)[:8]}"
