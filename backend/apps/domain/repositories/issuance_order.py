"""Puerto de órdenes de emisión firmadas (RF-26, INV-15)."""
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class IssuanceOrderRepository(Protocol):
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
    ) -> Any:
        """Crea la orden con sus espacios. Un espacio es `{number, role, designated_dni}`."""
        ...

    def get(self, order_id: Any) -> Any | None: ...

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
    ) -> Any: ...

    def signed_slots(self, order_id: Any) -> list[int]: ...

    def signed_by(self, order_id: Any) -> list[str]: ...

    def latest_pdf(self, order_id: Any) -> tuple[str, str]:
        """`(pdf_uri, pdf_sha256)` de la última versión: la de la última firma o la inicial."""
        ...

    def void(self, order_id: Any, *, reason: str, at: datetime) -> None: ...

    def slots(self, order_id: Any) -> list[dict[str, Any]]:
        """Espacios de la orden por número: `{number, role, designated_dni}` (`None` si no hay)."""
        ...

    def pending_order_id(self, enrollment_id: Any) -> Any | None:
        """Id de la orden no anulada de la promoción que aún no tiene todas sus firmas."""
        ...

    def authorized_order_id(self, enrollment_id: Any) -> Any | None:
        """Id de la orden no anulada de la promoción con todas sus firmas (la más antigua), o `None`."""
        ...

    def live_order_ids_for_certificate_type(self, certificate_type_id: Any) -> list[Any]:
        """Ids de las órdenes no anuladas de promociones de ese tipo que aún no terminaron de emitir."""
        ...

    def add_leaves(self, order_id: Any, leaves: Sequence[tuple[Any, str]]) -> None:
        """Guarda las hojas comprometidas `(person_enrollment_id, leaf_hex)`; el índice es la posición."""
        ...

    def leaves(self, order_id: Any) -> list[dict[str, Any]]:
        """Hojas por índice: `{person_enrollment_id (str), index, leaf (hex)}`."""
        ...

    def list_orders(self, enrollment_id: Any | None = None) -> list[Any]:
        """Órdenes (más recientes primero), opcionalmente de una promoción."""
        ...

    def signatures(self, order_id: Any) -> list[dict[str, Any]]:
        """Firmas por espacio: `{slot_number, signer_dni, signer_name, signed_at, signed_at_source, revocation_method}`."""
        ...
