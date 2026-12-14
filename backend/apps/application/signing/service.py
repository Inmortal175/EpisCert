"""Servicio de la orden de emisión firmada (RF-26, INV-15, INV-16).

Crea la orden sobre los participantes pendientes de una promoción, importa las firmas PAdES
(secuenciales, 1 a 4), las valida una por una y deja una pista de auditoría de cada resultado.
La capa de aplicación no importa Django ni infraestructura: el verificador PAdES y el validador
de confianza se inyectan (o se resuelven por el registro) y los repositorios son puertos.
"""
import hashlib
import logging
import secrets
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from apps.application.pdf_safety import pdf_has_javascript
from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError
from apps.domain.institution.identity import DEFAULT_ENTITY_NAME
from apps.domain.signing.merkle import merkle_root
from apps.domain.signing.order_pdf import OrderPdfContent, OrderPdfSlot, render_issuance_order_pdf
from apps.domain.signing.participants import order_leaves, stable_participant_data
from apps.domain.signing.rules import (
    ensure_signer_authorized,
    ensure_slot_can_be_signed,
    resolve_signed_at,
    validate_dni,
    validate_required_signatures,
    validate_signer_certificate,
)

logger = logging.getLogger(__name__)

MAX_SIGNED_PDF_BYTES = 5 * 1024 * 1024  # RN-26.12
ORDER_SALT_BYTES = 32
_CODE_ATTEMPTS = 5

AWAITING = "awaiting_signatures"
AUTHORIZED = "authorized"
VOID = "void"


@dataclass(frozen=True)
class OrderStatus:
    """Estado derivado de la orden (RN-26.19): no se almacena."""

    state: str
    signed: int
    required: int
    missing_slots: list[int]


def _registered(name: str) -> Any:
    return get_repository(name)


class IssuanceOrderService:
    def __init__(
        self,
        *,
        verifier: Any | None = None,
        trust_checker: Any | None = None,
        orders: Any | None = None,
        signers: Any | None = None,
        enrollments: Any | None = None,
        person_enrollments: Any | None = None,
        template_versions: Any | None = None,
        institution: Any | None = None,
        storage: Any | None = None,
        audit: Any | None = None,
        unit_of_work: Any | None = None,
        clock: Callable[[], datetime] | None = None,
        salt_source: Callable[[int], bytes] | None = None,
        tolerate_unknown_revocation: bool = False,
    ) -> None:
        self._verifier = verifier or _registered("order_signature_verifier")
        self._trust = trust_checker or _registered("certificate_trust")
        self._orders = orders or get_repository("issuance_order")
        self._signers = signers or get_repository("signer")
        self._enrollments = enrollments or get_repository("enrollment")
        self._person_enrollments = person_enrollments or get_repository("person_enrollment")
        self._template_versions = template_versions or get_repository("template_version")
        self._institution = institution or get_repository("institution_settings")
        self._storage = storage or get_repository("storage")
        self._audit = audit or get_repository("audit_log")
        self._uow = unit_of_work or get_repository("unit_of_work")
        self._clock = clock or (lambda: datetime.now(UTC))
        self._salt_source = salt_source or secrets.token_bytes
        self._tolerate_unknown_revocation = tolerate_unknown_revocation

    # --- Crear ---------------------------------------------------------------------------

    def create_order(
        self, enrollment_id: Any, slots: Sequence[Mapping[str, Any]], actor: str = ""
    ) -> Any:
        enrollment = self._enrollments.get(enrollment_id)
        if enrollment is None:
            raise DomainError("not_found")
        if enrollment.status != "ready":
            raise DomainError("enrollment_not_ready", "La promoción no está lista para emitir.")
        required = validate_required_signatures(len(slots))
        slot_specs = self._validated_slots(slots)
        template_version = self._template_versions.get_published_for_certificate_type(
            enrollment.certificate_type_id
        )
        if template_version is None:
            raise DomainError("enrollment_has_no_published_template")
        if self._orders.pending_order_id(enrollment.id) is not None:
            raise DomainError(
                "order_already_pending",
                "La promoción ya tiene una orden pendiente de firmas; anúlela o termínela.",
            )
        pending = sorted(
            self._person_enrollments.list_pending(enrollment.id), key=lambda p: str(p.id)
        )
        salt = self._salt_source(ORDER_SALT_BYTES)
        participants = [
            stable_participant_data(
                person_enrollment_id=p.id,
                dni=p.person.dni,
                full_name=p.person.full_name,
                email=p.person.email,
                row_data=p.row_data,
            )
            for p in pending
        ]
        leaves = order_leaves(salt, participants)
        data_root = merkle_root(leaves).hex()

        with self._uow.atomic():
            for attempt in range(_CODE_ATTEMPTS):
                code = self._new_code()
                pdf = self._render(
                    enrollment, template_version, code, len(pending), data_root, slot_specs
                )
                uri = self._storage.save(pdf, f"orders/{code}/order.pdf")
                try:
                    order = self._orders.create(
                        enrollment_id=enrollment.id,
                        template_version_id=template_version.id,
                        template_version_sha256=template_version.pdf_sha256,
                        code=code,
                        participants_count=len(pending),
                        data_root=data_root,
                        order_salt=salt.hex(),
                        required_signatures=required,
                        slots=slot_specs,
                        pdf_uri=uri,
                        pdf_sha256=hashlib.sha256(pdf).hexdigest(),
                    )
                    break
                except DomainError as exc:
                    self._storage.delete(uri)
                    if exc.code != "order_code_already_exists" or attempt == _CODE_ATTEMPTS - 1:
                        raise
            self._orders.add_leaves(order.id, [(p.id, leaf.hex()) for p, leaf in zip(pending, leaves, strict=True)])
            self._audit.create(
                action="issuance_order_created",
                entity_type="IssuanceOrder",
                entity_id=order.id,
                actor=actor,
                metadata={
                    "code": order.code,
                    "enrollment_id": str(enrollment.id),
                    "participants_count": len(pending),
                    "required_signatures": required,
                    "data_root": data_root,
                },
            )
        return order

    def _validated_slots(self, slots: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
        active = self._signers.active_dnis()
        specs: list[dict[str, Any]] = []
        for number, slot in enumerate(slots, start=1):
            designated = slot.get("designated_dni") or None
            if designated is not None:
                validate_dni(designated)
                if designated not in active:
                    raise DomainError(
                        "signer_not_authorized",
                        "El firmante designado no está registrado o fue desactivado.",
                    )
            specs.append(
                {"number": number, "role": (slot.get("role") or "").strip(), "designated_dni": designated}
            )
        return specs

    def _new_code(self) -> str:
        return f"OE-{self._clock().year}-{secrets.token_hex(3).upper()}"

    def _render(
        self, enrollment: Any, template_version: Any, code: str, count: int, data_root: str,
        slot_specs: Sequence[Mapping[str, Any]],
    ) -> bytes:
        names = {s["designated_dni"]: s for s in slot_specs if s["designated_dni"]}
        designated_names: dict[str, str] = {}
        for dni in names:
            signer = self._signers.find_by_dni(dni)
            designated_names[dni] = signer.full_name if signer else ""
        identity = self._institution.get()
        return render_issuance_order_pdf(
            OrderPdfContent(
                entity_name=getattr(identity, "display_name", "") or DEFAULT_ENTITY_NAME,
                order_code=code,
                enrollment_name=enrollment.name,
                certificate_type_name=enrollment.certificate_type.name,
                template_version_id=str(template_version.id),
                template_version_sha256=template_version.pdf_sha256,
                participants_count=count,
                data_root=data_root,
                created_on=self._clock().date(),
                slots=tuple(
                    OrderPdfSlot(
                        number=s["number"],
                        role=s["role"],
                        designated_name=designated_names.get(s["designated_dni"] or "", ""),
                    )
                    for s in slot_specs
                ),
            )
        )

    # --- Importar una firma ---------------------------------------------------------------

    def import_signature(self, order_id: Any, signed_pdf: bytes, actor: str = "") -> OrderStatus:
        order = self._orders.get(order_id)
        if order is None:
            raise DomainError("not_found")
        try:
            return self._import(order, signed_pdf, actor)
        except DomainError as exc:
            self._audit.create(
                action="issuance_order_sign_failed",
                entity_type="IssuanceOrder",
                entity_id=order.id,
                actor=actor,
                metadata={"code": exc.code, "pdf_sha256": hashlib.sha256(signed_pdf).hexdigest()},
            )
            raise

    def _import(self, order: Any, signed_pdf: bytes, actor: str) -> OrderStatus:
        if order.voided_at is not None:
            raise DomainError("order_voided", "La orden fue anulada y no admite firmas.")
        self._check_file(signed_pdf)
        signed_sha = hashlib.sha256(signed_pdf).hexdigest()
        previous_uri, previous_sha = self._orders.latest_pdf(order.id)
        signed_slots = self._orders.signed_slots(order.id)
        if signed_slots and signed_sha == previous_sha:
            return self.status(order.id)  # idempotente (RN-26.11)
        if len(signed_slots) >= order.required_signatures:
            raise DomainError("order_already_authorized", "La orden ya tiene todas sus firmas.")

        report = self._verifier.verify(
            previous_pdf=self._storage.get(previous_uri),
            signed_pdf=signed_pdf,
            previous_signature_count=len(signed_slots),
        )
        if report.signer_dni is None:
            raise DomainError(
                "signer_certificate_invalid",
                "El certificado no contiene un DNI reconocible del titular.",
            )
        now = self._clock()
        info = self._trust.check(report, now=now)
        validate_signer_certificate(
            info, now=now, tolerate_unknown_revocation=self._tolerate_unknown_revocation
        )
        slot = len(signed_slots) + 1
        designated = self._orders.slots(order.id)[slot - 1]["designated_dni"]
        ensure_signer_authorized(
            report.signer_dni, authorized_dnis=self._signers.active_dnis(), designated=designated
        )
        ensure_slot_can_be_signed(
            signed_slots=signed_slots,
            slot=slot,
            required=order.required_signatures,
            signer_dni=report.signer_dni,
            signed_by=self._orders.signed_by(order.id),
        )
        signed_at, source = resolve_signed_at(
            signing_time=None, tsa_time=report.timestamp_time, imported_at=now
        )

        uri = self._storage.save(signed_pdf, f"orders/{order.code}/signed-{slot}.pdf")
        try:
            with self._uow.atomic():
                self._orders.add_signature(
                    order_id=order.id,
                    slot_number=slot,
                    signer_dni=report.signer_dni,
                    pdf_uri=uri,
                    pdf_sha256=signed_sha,
                    certificate_serial=report.certificate_serial,
                    certificate_fingerprint=report.certificate_fingerprint,
                    signed_at=signed_at,
                    signed_at_source=source,
                    revocation_checked_at=now,
                    revocation_method=info.revocation_method,
                )
                self._audit.create(
                    action="issuance_order_signed",
                    entity_type="IssuanceOrder",
                    entity_id=order.id,
                    actor=actor,
                    metadata={
                        "slot": slot,
                        "signer_dni": report.signer_dni,
                        "certificate_fingerprint": report.certificate_fingerprint,
                    },
                )
                if slot == order.required_signatures:
                    self._audit.create(
                        action="issuance_order_authorized",
                        entity_type="IssuanceOrder",
                        entity_id=order.id,
                        actor=actor,
                        metadata={"signatures": slot},
                    )
        except Exception:
            self._storage.delete(uri)
            raise
        return self.status(order.id)

    @staticmethod
    def _check_file(data: bytes) -> None:
        if len(data) > MAX_SIGNED_PDF_BYTES:
            raise DomainError("signed_pdf_too_large", "El PDF firmado supera el tamaño permitido.")
        if not data.startswith(b"%PDF-"):
            raise DomainError("invalid_pdf", "El archivo no es un PDF.")
        if pdf_has_javascript(data):
            raise DomainError("pdf_has_javascript", "El PDF contiene scripts o acciones automáticas.")

    # --- Anular y consultar ---------------------------------------------------------------

    def void(self, order_id: Any, reason: str, actor: str = "") -> None:
        if not (reason or "").strip():
            raise DomainError("void_reason_required", "Indique el motivo de la anulación.")
        order = self._orders.get(order_id)
        if order is None:
            raise DomainError("not_found")
        if order.voided_at is not None:
            return
        with self._uow.atomic():
            self._orders.void(order.id, reason=reason.strip(), at=self._clock())
            self._audit.create(
                action="issuance_order_voided",
                entity_type="IssuanceOrder",
                entity_id=order.id,
                actor=actor,
                metadata={"reason": reason.strip()},
            )

    def void_live_orders(self, enrollment_id: Any, reason: str, actor: str = "") -> int:
        """Anula las órdenes vigentes de la promoción cuando sus datos cambian (RN-26.9)."""
        count = 0
        for order in self._orders.list_orders(enrollment_id):
            if order.voided_at is None:
                self.void(order.id, reason, actor=actor)
                count += 1
        return count

    def void_live_orders_for_certificate_type(
        self, certificate_type_id: Any, reason: str, actor: str = ""
    ) -> int:
        """Anula las órdenes vigentes del tipo de certificado cuando cambia su plantilla (RN-26.9).

        Las promociones ya emitidas por completo no se tocan: sus certificados conservan su orden.
        """
        count = 0
        for order_id in self._orders.live_order_ids_for_certificate_type(certificate_type_id):
            self.void(order_id, reason, actor=actor)
            count += 1
        return count

    def status(self, order_id: Any) -> OrderStatus:
        order = self._orders.get(order_id)
        if order is None:
            raise DomainError("not_found")
        signed = self._orders.signed_slots(order.id)
        required = order.required_signatures
        missing = [n for n in range(1, required + 1) if n not in signed]
        if order.voided_at is not None:
            state = VOID
        elif len(signed) >= required:
            state = AUTHORIZED
        else:
            state = AWAITING
        return OrderStatus(state=state, signed=len(signed), required=required, missing_slots=missing)

    def is_authorized(self, order_id: Any) -> bool:
        return self.status(order_id).state == AUTHORIZED

    # --- Firmantes -------------------------------------------------------------------------

    def register_signer(
        self, dni: str, full_name: str, certificate_fingerprint: str = "", actor: str = ""
    ) -> Any:
        with self._uow.atomic():
            signer = self._signers.add(
                dni=dni, full_name=full_name, certificate_fingerprint=certificate_fingerprint
            )
            self._audit.create(
                action="signer_registered",
                entity_type="Signer",
                entity_id=getattr(signer, "id", None),
                actor=actor,
                metadata={"dni": dni, "certificate_fingerprint": certificate_fingerprint},
            )
        return signer

    def remove_signer(self, dni: str, actor: str = "") -> None:
        with self._uow.atomic():
            self._signers.deactivate(dni)
            self._audit.create(
                action="signer_removed",
                entity_type="Signer",
                actor=actor,
                metadata={"dni": dni},
            )

    # --- Consultas y ajustes (API, RF-26) ---------------------------------------------------

    def list_orders(self, enrollment_id: Any | None = None) -> list[dict[str, Any]]:
        return [self._describe(order) for order in self._orders.list_orders(enrollment_id)]

    def describe(self, order_id: Any) -> dict[str, Any]:
        order = self._orders.get(order_id)
        if order is None:
            raise DomainError("not_found")
        return self._describe(order)

    def download(self, order_id: Any) -> tuple[str, str, str]:
        """`(code, pdf_uri, pdf_sha256)` de la última versión del PDF de la orden."""
        order = self._orders.get(order_id)
        if order is None:
            raise DomainError("not_found")
        uri, sha = self._orders.latest_pdf(order.id)
        return order.code, uri, sha

    def _describe(self, order: Any) -> dict[str, Any]:
        status = self.status(order.id)
        signatures = {s["slot_number"]: s for s in self._orders.signatures(order.id)}
        names = {s.dni: s.full_name for s in self._signers.list_all()}
        slots = []
        for slot in self._orders.slots(order.id):
            signed = signatures.get(slot["number"])
            designated = slot["designated_dni"]
            slots.append(
                {
                    "number": slot["number"],
                    "role": slot["role"],
                    "designated_dni": designated,
                    "designated_name": names.get(designated, "") if designated else "",
                    "signature": (
                        None
                        if signed is None
                        else {
                            "signer_dni": signed["signer_dni"],
                            "signer_name": signed["signer_name"],
                            "signed_at": signed["signed_at"],
                            "signed_at_source": signed["signed_at_source"],
                            "revocation_method": signed["revocation_method"],
                        }
                    ),
                }
            )
        return {
            "id": order.id,
            "code": order.code,
            "enrollment_id": order.enrollment_id,
            "state": status.state,
            "participants_count": order.participants_count,
            "required_signatures": order.required_signatures,
            "signed": status.signed,
            "missing_slots": status.missing_slots,
            "data_root": order.data_root,
            "created_at": order.created_at,
            "voided_at": order.voided_at,
            "void_reason": order.void_reason,
            "slots": slots,
        }

    def list_signers(self) -> list[Any]:
        return self._signers.list_all()

    def signed_order_required(self) -> bool:
        return self._institution.signed_order_required()

    def set_signed_order_required(self, value: bool, actor: str = "") -> bool:
        """Activa o desactiva el requisito. Desactivarlo siempre se permite (RN-26.2)."""
        with self._uow.atomic():
            self._institution.set_signed_order_required(value)
            self._audit.create(
                action="signed_order_required_changed",
                entity_type="InstitutionSettings",
                actor=actor,
                metadata={"signed_order_required": bool(value)},
            )
        return bool(value)
