"""Reglas de la firma digital con DNIe (RF-26, INV-15, INV-16). Dominio puro, sin Django."""
import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from apps.domain.exceptions import DomainError

MIN_REQUIRED_SIGNATURES = 1
MAX_REQUIRED_SIGNATURES = 4  # RN-26.16: cabe en el certificado y limita la logística de firmantes

ACCEPTED_SUB_FILTERS = frozenset({"ETSI.CAdES.detached", "adbe.pkcs7.detached"})
ACCEPTED_DIGESTS = frozenset({"sha256", "sha384", "sha512"})
MIN_RSA_BITS = 2048

# RN-26.28: solo estos campos de una firma se muestran públicamente (sin DNI ni datos del equipo).
PUBLIC_SIGNATURE_FIELDS = ("signer_name", "role", "signed_at", "slot")

_DNI_FORMAT = re.compile(r"[0-9]{8}")

SignedAtSource = Literal["system", "tsa"]


class SignatureStatus(StrEnum):
    UNSIGNED = "unsigned"
    PARTIALLY_SIGNED = "partially_signed"
    SIGNED = "signed"


@dataclass(frozen=True)
class SignerCertificateInfo:
    """Datos del certificado X.509 del firmante ya extraídos por la infraestructura."""

    dni: str
    not_before: datetime
    not_after: datetime
    non_repudiation: bool
    issuer_trusted: bool
    revoked: bool | None  # None = no se pudo comprobar (RN-26.27)
    revocation_method: str = "none"  # "ocsp" | "crl" | "none" (RN-26.27)


@dataclass(frozen=True)
class SignatureProfile:
    """Perfil de la firma CMS ya extraído del PDF (RN-26.25)."""

    sub_filter: str
    digest_algorithm: str
    rsa_bits: int
    has_signing_certificate_v2: bool


def validate_required_signatures(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not (
        MIN_REQUIRED_SIGNATURES <= value <= MAX_REQUIRED_SIGNATURES
    ):
        raise DomainError(
            "invalid_required_signatures",
            f"Las firmas requeridas deben ser un entero entre {MIN_REQUIRED_SIGNATURES} "
            f"y {MAX_REQUIRED_SIGNATURES}.",
        )
    return value


def signature_status_for(signed_count: int, required: int) -> SignatureStatus:
    if signed_count > required:
        raise DomainError(
            "signature_count_exceeds_required",
            "La orden tiene más firmas que las requeridas.",
        )
    if signed_count == 0:
        return SignatureStatus.UNSIGNED
    if signed_count == required:
        return SignatureStatus.SIGNED
    return SignatureStatus.PARTIALLY_SIGNED


def ensure_slot_can_be_signed(
    *,
    signed_slots: Sequence[int],
    slot: int,
    required: int,
    signer_dni: str,
    signed_by: Collection[str],
) -> None:
    """Solo se acepta la siguiente firma en orden (RN-26.18) y de un firmante distinto."""
    if len(signed_slots) >= required:
        raise DomainError(
            "order_already_authorized", "La orden ya tiene todas sus firmas."
        )
    if slot != len(signed_slots) + 1:
        raise DomainError(
            "signature_slot_out_of_order",
            f"La siguiente firma pendiente es la {len(signed_slots) + 1}.",
        )
    if signer_dni in signed_by:
        raise DomainError(
            "signer_already_signed",
            "Este firmante ya firmó otro espacio de la misma orden.",
        )


def validate_dni(value: Any) -> str:
    if not isinstance(value, str) or not _DNI_FORMAT.fullmatch(value):
        raise DomainError("invalid_dni", "El DNI debe tener exactamente 8 dígitos.")
    return value


def ensure_signer_authorized(
    dni: str, *, authorized_dnis: Collection[str], designated: str | None = None
) -> None:
    if dni not in authorized_dnis:
        raise DomainError(
            "signer_not_authorized", "El titular del DNI no está autorizado para firmar."
        )
    if designated is not None and dni != designated:
        raise DomainError(
            "signer_not_designated", "Este espacio de firma está reservado a otro firmante."
        )


def validate_signer_certificate(
    info: SignerCertificateInfo,
    *,
    now: datetime,
    tolerate_unknown_revocation: bool = False,
) -> None:
    if now.tzinfo is None:
        raise ValueError("`now` debe tener zona horaria")
    invalid = DomainError(
        "signer_certificate_invalid", "El certificado del firmante no es válido."
    )
    if not (info.not_before <= now <= info.not_after):
        raise invalid
    if not info.non_repudiation or not info.issuer_trusted or info.revoked is True:
        raise invalid
    if info.revoked is None and not tolerate_unknown_revocation:
        raise DomainError(
            "signer_revocation_unknown",
            "No se pudo comprobar si el certificado del firmante fue revocado.",
        )


def validate_signature_profile(profile: SignatureProfile) -> None:
    if (
        profile.sub_filter not in ACCEPTED_SUB_FILTERS
        or profile.digest_algorithm not in ACCEPTED_DIGESTS
        or profile.rsa_bits < MIN_RSA_BITS
        or not profile.has_signing_certificate_v2
    ):
        raise DomainError(
            "signature_profile_unsupported",
            "El perfil de la firma no es aceptado (formato, algoritmo o certificado).",
        )


def resolve_signed_at(
    *, signing_time: datetime | None, tsa_time: datetime | None, imported_at: datetime
) -> tuple[datetime, SignedAtSource]:
    """RN-26.26: solo un sello de tiempo prueba la fecha; `signingTime` lo declara el firmante."""
    if tsa_time is not None:
        return tsa_time, "tsa"
    return imported_at, "system"


def public_signature_fields(raw: Mapping[str, Any]) -> dict[str, Any]:
    return {key: raw[key] for key in PUBLIC_SIGNATURE_FIELDS if key in raw}


_SUBJECT_SERIAL = re.compile(r"(?:PNOPE|IDCPE)-([0-9]{8})")


def signer_dni_from_subject(serial_number: str | None) -> str | None:
    """DNI del `serialNumber` del certificado de RENIEC (`PNOPE-<DNI>`); None si no calza (RN-26.8)."""
    if not isinstance(serial_number, str):
        return None
    match = _SUBJECT_SERIAL.fullmatch(serial_number)
    return match.group(1) if match else None
