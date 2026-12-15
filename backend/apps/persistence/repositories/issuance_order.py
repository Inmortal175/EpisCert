from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from django.db import IntegrityError, transaction

from apps.domain.exceptions import DomainError
from apps.domain.signing.rules import MAX_REQUIRED_SIGNATURES, MIN_REQUIRED_SIGNATURES
from apps.persistence.locks import lock_row
from apps.persistence.models import IssuanceOrder, OrderLeaf, OrderSignature, OrderSlot, Signer


class DjangoIssuanceOrderRepository:
    """Órdenes de emisión firmadas respaldadas por el ORM (RF-26, INV-15)."""

    def create(
        self,
        *,
        enrollment_id: Any,
        template_version_id: Any,
        template_version_sha256: str,
        code: str,
        participants_count: int,
        data_root: str,
        order_salt: str,
        required_signatures: int,
        slots: Sequence[Mapping[str, Any]],
        pdf_uri: str,
        pdf_sha256: str,
    ) -> IssuanceOrder:
        if not (
            MIN_REQUIRED_SIGNATURES <= required_signatures <= MAX_REQUIRED_SIGNATURES
            and len(slots) == required_signatures
        ):
            raise DomainError(
                "invalid_required_signatures",
                "La orden debe tener tantos espacios de firma como firmas requeridas (1 a 4).",
            )
        designated_dnis = [slot["designated_dni"] for slot in slots if slot.get("designated_dni")]
        designated = {s.dni: s for s in Signer.objects.filter(dni__in=designated_dnis)}
        duplicate = DomainError("order_code_already_exists", "Ya existe una orden con ese código.")
        if IssuanceOrder.objects.filter(code=code).exists():
            raise duplicate
        try:
            with transaction.atomic():
                order = IssuanceOrder.objects.create(
                    enrollment_id=enrollment_id,
                    template_version_id=template_version_id,
                    template_version_sha256=template_version_sha256,
                    code=code,
                    participants_count=participants_count,
                    data_root=data_root,
                    order_salt=order_salt,
                    required_signatures=required_signatures,
                    pdf_uri=pdf_uri,
                    pdf_sha256=pdf_sha256,
                )
                OrderSlot.objects.bulk_create(
                    OrderSlot(
                        order=order,
                        number=slot["number"],
                        role=slot.get("role", ""),
                        designated_signer=designated.get(slot.get("designated_dni")),
                    )
                    for slot in slots
                )
        except IntegrityError as exc:
            if IssuanceOrder.objects.filter(code=code).exists():
                raise duplicate from exc
            raise
        return order

    def get(self, order_id: Any) -> IssuanceOrder | None:
        return IssuanceOrder.objects.filter(id=order_id).first()

    def add_signature(
        self,
        *,
        order_id: Any,
        slot_number: int,
        signer_dni: str,
        pdf_uri: str,
        pdf_sha256: str,
        certificate_serial: str,
        certificate_fingerprint: str,
        signed_at: datetime,
        signed_at_source: str,
        revocation_checked_at: datetime,
        revocation_method: str,
    ) -> OrderSignature:
        slot = OrderSlot.objects.filter(order_id=order_id, number=slot_number).first()
        if slot is None:
            raise DomainError(
                "signature_slot_out_of_order", "El espacio de firma no existe en la orden."
            )
        signer = Signer.objects.filter(dni=signer_dni).first()
        if signer is None:
            raise DomainError(
                "signer_not_authorized", "El titular del DNI no está autorizado para firmar."
            )
        slot_taken = DomainError("signature_slot_out_of_order", "Ese espacio de firma ya fue firmado.")
        already_signed = DomainError(
            "signer_already_signed", "Este firmante ya firmó otro espacio de la misma orden."
        )
        try:
            with transaction.atomic():
                lock_row(IssuanceOrder, order_id)
                if OrderSignature.objects.filter(slot=slot).exists():
                    raise slot_taken
                if OrderSignature.objects.filter(order_id=order_id, signer=signer).exists():
                    raise already_signed
                return OrderSignature.objects.create(
                    order_id=order_id,
                    slot=slot,
                    signer=signer,
                    pdf_uri=pdf_uri,
                    pdf_sha256=pdf_sha256,
                    certificate_serial=certificate_serial,
                    certificate_fingerprint=certificate_fingerprint,
                    signed_at=signed_at,
                    signed_at_source=signed_at_source,
                    revocation_checked_at=revocation_checked_at,
                    revocation_method=revocation_method,
                )
        except IntegrityError as exc:
            # Los UNIQUE son la garantía real frente a dos importaciones concurrentes.
            if OrderSignature.objects.filter(slot=slot).exists():
                raise slot_taken from exc
            if OrderSignature.objects.filter(order_id=order_id, signer=signer).exists():
                raise already_signed from exc
            raise

    def signed_slots(self, order_id: Any) -> list[int]:
        return list(
            OrderSignature.objects.filter(order_id=order_id)
            .order_by("slot__number")
            .values_list("slot__number", flat=True)
        )

    def signed_by(self, order_id: Any) -> list[str]:
        return list(
            OrderSignature.objects.filter(order_id=order_id)
            .order_by("slot__number")
            .values_list("signer__dni", flat=True)
        )

    def latest_pdf(self, order_id: Any) -> tuple[str, str]:
        last = (
            OrderSignature.objects.filter(order_id=order_id).order_by("-slot__number").first()
        )
        if last is not None:
            return last.pdf_uri, last.pdf_sha256
        order = IssuanceOrder.objects.get(id=order_id)
        return order.pdf_uri, order.pdf_sha256

    def void(self, order_id: Any, *, reason: str, at: datetime) -> None:
        IssuanceOrder.objects.filter(id=order_id, voided_at__isnull=True).update(
            voided_at=at, void_reason=reason
        )

    def slots(self, order_id: Any) -> list[dict[str, Any]]:
        return [
            {
                "number": slot.number,
                "role": slot.role,
                "designated_dni": slot.designated_signer.dni if slot.designated_signer else None,
            }
            for slot in OrderSlot.objects.filter(order_id=order_id)
            .select_related("designated_signer")
            .order_by("number")
        ]

    def pending_order_id(self, enrollment_id: Any) -> Any | None:
        for order in IssuanceOrder.objects.filter(
            enrollment_id=enrollment_id, voided_at__isnull=True
        ).order_by("created_at"):
            if OrderSignature.objects.filter(order=order).count() < order.required_signatures:
                return order.id
        return None

    def authorized_order_id(self, enrollment_id: Any) -> Any | None:
        for order in IssuanceOrder.objects.filter(
            enrollment_id=enrollment_id, voided_at__isnull=True
        ).order_by("created_at"):
            if OrderSignature.objects.filter(order=order).count() >= order.required_signatures:
                return order.id
        return None

    def live_order_ids_for_certificate_type(self, certificate_type_id: Any) -> list[Any]:
        return list(
            IssuanceOrder.objects.filter(
                voided_at__isnull=True,
                enrollment__certificate_type_id=certificate_type_id,
            )
            .exclude(enrollment__status="issued")
            .values_list("id", flat=True)
        )

    def add_leaves(self, order_id: Any, leaves: Sequence[tuple[Any, str]]) -> None:
        OrderLeaf.objects.bulk_create(
            OrderLeaf(
                order_id=order_id,
                person_enrollment_id=person_enrollment_id,
                leaf_index=index,
                leaf_hash=leaf,
            )
            for index, (person_enrollment_id, leaf) in enumerate(leaves)
        )

    def leaves(self, order_id: Any) -> list[dict[str, Any]]:
        return [
            {
                "person_enrollment_id": str(row.person_enrollment_id),
                "index": row.leaf_index,
                "leaf": row.leaf_hash,
            }
            for row in OrderLeaf.objects.filter(order_id=order_id).order_by("leaf_index")
        ]

    def list_orders(self, enrollment_id: Any | None = None) -> list[IssuanceOrder]:
        queryset = IssuanceOrder.objects.all()
        if enrollment_id is not None:
            queryset = queryset.filter(enrollment_id=enrollment_id)
        return list(queryset.order_by("-created_at"))

    def signatures(self, order_id: Any) -> list[dict[str, Any]]:
        return [
            {
                "slot_number": row.slot.number,
                "signer_dni": row.signer.dni,
                "signer_name": row.signer.full_name,
                "signed_at": row.signed_at,
                "signed_at_source": row.signed_at_source,
                "revocation_method": row.revocation_method,
            }
            for row in OrderSignature.objects.filter(order_id=order_id)
            .select_related("slot", "signer")
            .order_by("slot__number")
        ]
