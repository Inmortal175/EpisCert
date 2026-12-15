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
from apps.domain.signing.merkle import inclusion_proof, leaf_hash, verify_inclusion
from apps.domain.signing.participants import stable_participant_data

from .batch import BatchResult, IssueOutcome
from .snapshot import SnapshotBuilder

logger = logging.getLogger(__name__)

DEFAULT_ASYNC_THRESHOLD = 100


def _registered(name: str, default: Any) -> Any:
    """Return a value registered by an outer layer, or `default` if absent."""
    try:
        return get_repository(name)
    except RuntimeError:
        return default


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
        issuance_queue: Any | None = None,
        async_threshold: int | None = None,
        infrastructure_errors: tuple[type[BaseException], ...] | None = None,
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
        self._queue = issuance_queue
        self._orders: Any | None = None
        self._order_cache: dict[str, dict] = {}
        # int, or a zero-arg callable registered by the infrastructure layer.
        self._async_threshold = (
            async_threshold
            if async_threshold is not None
            else _registered("issuance_async_threshold", DEFAULT_ASYNC_THRESHOLD)
        )
        # Errors of the environment (DB/storage down), not of one row's data
        # (RN-09.16): they propagate so the worker retries instead of marking
        # the row as `error`.
        self._infrastructure_errors = infrastructure_errors or _registered(
            "infrastructure_errors", (OSError,)
        )

    # --- Orden de emisión firmada (RF-26, RN-26.10, INV-15) -----------------------------

    def _order_context(self, enrollment_id: Any, *, refresh: bool = False) -> dict | None:
        """Orden autorizada de la promoción, o `None` si el requisito está desactivado.

        Con `signed_order_required` y sin orden autorizada la emisión se rechaza antes de
        tocar nada (`signed_order_required`).
        """
        if not self._institution.signed_order_required():
            return None
        cached = self._order_cache.get(str(enrollment_id))
        if cached is not None and not refresh:
            return cached
        orders = self._orders_port()
        order_id = orders.authorized_order_id(enrollment_id)
        if order_id is None:
            raise DomainError(
                "signed_order_required",
                "La emisión exige una orden de emisión firmada y autorizada.",
            )
        order = orders.get(order_id)
        leaves = orders.leaves(order_id)
        context = {
            "order": order,
            "by_participant": {row["person_enrollment_id"]: row for row in leaves},
            "leaves": [bytes.fromhex(row["leaf"]) for row in leaves],
            "salt": bytes.fromhex(order.order_salt),
            "root": bytes.fromhex(order.data_root),
        }
        self._order_cache[str(enrollment_id)] = context
        return context

    def _check_order_template(self, enrollment_id: Any, template_version: Any) -> None:
        """La plantilla a emitir debe ser la que firmó la orden (RN-26.9, INV-15).

        Cubre cualquier camino por el que cambie la versión vigente después de firmar.
        """
        context = self._order_context(enrollment_id)
        if context is None:
            return
        order = context["order"]
        if (
            str(order.template_version_id) != str(template_version.id)
            or order.template_version_sha256 != template_version.pdf_sha256
        ):
            raise DomainError(
                "order_template_mismatch",
                "La plantilla vigente no es la que firmó la orden de emisión.",
            )

    def _orders_port(self) -> Any:
        if self._orders is None:
            self._orders = get_repository("issuance_order")
        return self._orders

    def _order_binding(self, person_enrollment: Any) -> dict:
        """Hoja y prueba de Merkle de la fila; falla con `order_data_mismatch` si no coincide."""
        context = self._order_context(person_enrollment.enrollment_id)
        if context is None:
            return {}
        mismatch = DomainError(
            "order_data_mismatch",
            "Los datos del participante no coinciden con los de la orden firmada.",
        )
        stored = context["by_participant"].get(str(person_enrollment.id))
        if stored is None:
            raise mismatch
        person = person_enrollment.person
        leaf = leaf_hash(
            context["salt"],
            stable_participant_data(
                person_enrollment_id=person_enrollment.id,
                dni=person.dni,
                full_name=person.full_name,
                email=person.email,
                row_data=person_enrollment.row_data,
            ),
        )
        index = stored["index"]
        proof = inclusion_proof(context["leaves"], index)
        if leaf.hex() != stored["leaf"] or not verify_inclusion(
            leaf, index, len(context["leaves"]), proof, context["root"]
        ):
            raise mismatch
        return {
            "order_id": context["order"].id,
            "order_leaf_index": index,
            "order_proof": [h.hex() for h in proof],
        }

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
        if self._defers_writes():
            # RN-09.23: sin leer lo recién escrito no cabe un lote en una sola
            # transacción; va fila por fila, como en el worker.
            self._mark_issuing(enrollment_id, allowed=("ready",))
            return self.process_enrollment(enrollment_id)
        with self._uow.atomic():
            enrollment = self._enrollments.get_for_update(enrollment_id)
            if enrollment is None:
                raise DomainError("not_found")
            if enrollment.status != "ready":
                raise DomainError("enrollment_not_ready")
            self._order_context(enrollment_id, refresh=True)

            template_version = (
                self._template_versions.get_published_for_certificate_type(
                    enrollment.certificate_type_id
                )
            )
            if template_version is None:
                raise DomainError("no_published_template")
            self._check_order_template(enrollment_id, template_version)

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

    def request_issue(self, enrollment_id: Any) -> IssueOutcome:
        """Issue now (small batch) or hand the batch to the worker (RN-09.12)."""
        enrollment = self._enrollments.get(enrollment_id)
        if enrollment is None:
            raise DomainError("not_found")

        pending = self._person_enrollments.count_for_enrollment(
            enrollment_id, "pending"
        )
        if (
            enrollment.status == "ready"
            and pending <= self._threshold()
            and not self._defers_writes()
        ):
            return IssueOutcome(
                mode="sync",
                enrollment_id=enrollment_id,
                batch=self.issue_batch(enrollment_id),
            )
        return self._enqueue(enrollment_id)

    def _threshold(self) -> int:
        value = self._async_threshold
        return value() if callable(value) else value

    def _defers_writes(self) -> bool:
        return getattr(self._uow, "defers_writes", False)

    def _enqueue(self, enrollment_id: Any) -> IssueOutcome:
        # `issuing` is accepted to resume an interrupted batch (RN-09.15).
        total = self._mark_issuing(
            enrollment_id,
            allowed=("ready", "issuing"),
            # After commit: the worker must see `issuing` when it starts.
            after_commit=lambda: self._queue_port().enqueue(enrollment_id),
        )
        return IssueOutcome(mode="async", enrollment_id=enrollment_id, total=total)

    def _mark_issuing(self, enrollment_id: Any, *, allowed, after_commit=None) -> int:
        """Comprueba que el lote se puede emitir, lo marca `issuing` y cuenta sus filas."""
        with self._uow.atomic():
            enrollment = self._enrollments.get_for_update(enrollment_id)
            if enrollment is None:
                raise DomainError("not_found")
            if enrollment.status not in allowed:
                raise DomainError("enrollment_not_ready")
            self._order_context(enrollment_id, refresh=True)
            published = self._template_versions.get_published_for_certificate_type(
                enrollment.certificate_type_id
            )
            if published is None:
                raise DomainError("no_published_template")
            self._check_order_template(enrollment_id, published)

            total = self._person_enrollments.count_for_enrollment(
                enrollment_id, "pending"
            )
            if enrollment.status == "ready":
                self._enrollments.set_status(enrollment, "issuing")
            if after_commit is not None:
                self._uow.on_commit(after_commit)
        return total

    def _queue_port(self) -> Any:
        if self._queue is None:
            self._queue = get_repository("issuance_queue")
        return self._queue

    def process_chunk(self, enrollment_id: Any, limit: int) -> tuple[BatchResult, int]:
        """Issue up to `limit` rows and report how many are left (RN-09.20)."""
        result = self.process_enrollment(enrollment_id, limit=limit)
        remaining = self._person_enrollments.count_for_enrollment(
            enrollment_id, "pending"
        )
        return result, remaining

    def continue_batch(self, enrollment_id: Any) -> None:
        """Publish the message for the next chunk (RN-09.20)."""
        self._queue_port().enqueue(enrollment_id)

    def process_enrollment(
        self, enrollment_id: Any, limit: int | None = None
    ) -> BatchResult:
        """Worker body: issue pending rows (all, or `limit`), one transaction per row.

        Idempotent and resumable (INV-06, RN-09.13): rows are locked and
        re-checked inside their own transaction, so a duplicated or retried run
        never duplicates a certificate nor flags an issued row as `error`.
        Domain errors are isolated per row (RN-09.2); infrastructure errors
        propagate so the task is retried (RN-09.16).
        """
        enrollment = self._enrollments.get(enrollment_id)
        if enrollment is None:
            raise DomainError("not_found")
        if enrollment.status == "issued":
            return BatchResult(enrollment_id=enrollment_id, issued=0, errors=0, skipped=0)
        if enrollment.status != "issuing":
            raise DomainError("enrollment_not_issuing")
        self._order_context(enrollment_id, refresh=True)

        template_version = self._template_versions.get_published_for_certificate_type(
            enrollment.certificate_type_id
        )
        if template_version is None:
            raise DomainError("no_published_template")
        self._check_order_template(enrollment_id, template_version)

        issued = errors = skipped = 0
        error_details: list[dict] = []
        for listed in self._person_enrollments.list_pending(enrollment_id)[:limit]:
            outcome, detail = self._issue_row(listed, template_version)
            if outcome == "issued":
                issued += 1
            elif outcome == "skipped":
                skipped += 1
            else:
                errors += 1
                error_details.append(detail)

        self._close_async(
            enrollment_id, issued, errors, skipped, chunked=limit is not None
        )
        return BatchResult(
            enrollment_id=enrollment_id,
            issued=issued,
            errors=errors,
            skipped=skipped,
            error_details=error_details,
        )

    def _issue_row(self, listed: Any, template_version: Any) -> tuple[str, dict | None]:
        try:
            with self._uow.atomic():
                row = self._person_enrollments.get_for_update(listed.id)
                if row is None or row.status != "pending":
                    return "skipped", None
                if self._certificates.get_by_person_enrollment(row.id) is not None:
                    return "skipped", None
                self._render_and_persist(row, template_version)
                return "issued", None
        except self._infrastructure_errors:
            raise
        except Exception as exc:  # noqa: BLE001 - isolate per-row failures (RN-09.2)
            logger.exception("issuance failed for person_enrollment %s", listed.id)
            self._mark_failure(listed, exc)
            return "error", {
                "person_enrollment_id": str(listed.id),
                "error_code": getattr(exc, "code", "error"),
                "error_message": str(exc),
            }

    def _close_async(
        self,
        enrollment_id: Any,
        issued: int,
        errors: int,
        skipped: int,
        chunked: bool = False,
    ) -> None:
        with self._uow.atomic():
            enrollment = self._enrollments.get_for_update(enrollment_id)
            if enrollment is None or enrollment.status != "issuing":
                return  # closed by another run
            if self._person_enrollments.count_for_enrollment(enrollment_id, "pending"):
                return  # rows added meanwhile: a resume will pick them up
            if chunked:  # the audit reports the whole batch, not the last chunk
                count = self._person_enrollments.count_for_enrollment
                issued = count(enrollment_id, "issued")
                errors = count(enrollment_id, "error")
                skipped = count(enrollment_id, "skipped")
            self._enrollments.set_status(enrollment, "issued")
            self._audit.create(
                action="enrollment_issued",
                entity_type="Enrollment",
                entity_id=enrollment.id,
                metadata={
                    "issued": issued,
                    "errors": errors,
                    "skipped": skipped,
                    "mode": "async",
                },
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
        order_binding = self._order_binding(person_enrollment)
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
            **order_binding,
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
