"""Datos estables del participante que compromete la orden de emisión (RF-26, RN-26.4).

Dominio puro. La misma función arma la hoja al crear la orden y al emitir (T-274), así que no
puede incluir nada que cambie entre ambos momentos: la fecha de emisión y el código del
certificado quedan fuera.
"""
from collections.abc import Mapping, Sequence
from typing import Any

from apps.domain.exceptions import DomainError
from apps.domain.signing.merkle import leaf_hash


def _json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def stable_participant_data(
    *,
    person_enrollment_id: Any,
    dni: str,
    full_name: str,
    email: str | None,
    row_data: Mapping[str, Any] | None,
) -> dict[str, Any]:
    return {
        "person_enrollment_id": str(person_enrollment_id),
        "dni": dni,
        "full_name": full_name,
        "email": email or "",
        "row_data": _json_safe(dict(row_data or {})),
    }


def order_leaves(salt: bytes, participants: Sequence[Mapping[str, Any]]) -> list[bytes]:
    """Hojas del árbol, en el orden recibido (el llamador ordena por id de `PersonEnrollment`)."""
    if not participants:
        raise DomainError(
            "no_pending_participants", "La promoción no tiene participantes pendientes."
        )
    return [leaf_hash(salt, participant) for participant in participants]
