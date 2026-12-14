"""Verification application service (RF-11, RF-12).

Public verification by DNI and by opaque QR token. The service returns
whitelisted DTOs only and audits every attempt (RNF-25). No Django import:
repositories are injected or resolved from the registry (ADR-013).

Lookups are cached (RN-11.11, RN-12.7, ADR-026). What is cached is only the
data read from PostgreSQL; the per-request work (audit, scan_count, expiry
check against the current time) always runs.
"""
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any

from apps.application.pdf_safety import signature_has_sensitive_metadata
from apps.application.registry import get_repository
from apps.domain.cache import NullVerificationCache
from apps.domain.exceptions import DomainError
from apps.domain.signing.merkle import verify_inclusion

from .dto import (
    CertificateDocument,
    CertificateSummary,
    CertificateView,
    OrderSigner,
    SignedOrderView,
)


@dataclass(frozen=True)
class _DniLookup:
    """Cached result of a DNI lookup; `person_id is None` means not found."""

    person_id: Any
    summaries: tuple[CertificateSummary, ...]


@dataclass(frozen=True)
class _TokenLookup:
    """Cached result of a token lookup; `token_id is None` means not found."""

    token_id: Any
    expires_at: datetime | None = None
    view: CertificateView | None = None
    document: CertificateDocument | None = None


def _default_cache() -> Any:
    try:
        return get_repository("verification_cache")
    except RuntimeError:
        return NullVerificationCache()


class VerificationService:
    """Resolve public certificate information without exposing PII."""

    def __init__(
        self,
        person_repository: Any | None = None,
        certificate_repository: Any | None = None,
        verification_token_repository: Any | None = None,
        audit_log_repository: Any | None = None,
        verification_cache: Any | None = None,
        order_repository: Any | None = None,
        storage: Any | None = None,
    ) -> None:
        self._persons = person_repository or get_repository("person")
        self._certificates = certificate_repository or get_repository("certificate")
        self._tokens = verification_token_repository or get_repository(
            "verification_token"
        )
        self._audit = audit_log_repository or get_repository("audit_log")
        self._cache = verification_cache or _default_cache()
        self._orders_port = order_repository
        self._storage_port = storage

    def by_dni(self, dni: str, ip: str = "") -> list[CertificateSummary]:
        """Return a whitelisted summary list; uniform empty list if unknown."""
        lookup = self._cache.get_or_load(
            "dni",
            dni,
            lambda: self._load_dni(dni),
            is_negative=lambda result: result.person_id is None,
        )

        if lookup.person_id is None:
            self._record("verify_by_dni", "Person", None, ip, "not_found")
            return []
        if not lookup.summaries:
            self._record("verify_by_dni", "Person", lookup.person_id, ip, "empty")
            return []

        self._record(
            "verify_by_dni",
            "Person",
            lookup.person_id,
            ip,
            "ok",
            count=len(lookup.summaries),
        )
        return list(lookup.summaries)

    def by_token(self, token: str, ip: str = "") -> CertificateView:
        """Resolve a QR token, registering the scan; raises 404/410 codes."""
        return self._resolve_token(token, ip).view

    def document_by_token(self, token: str, ip: str = "") -> CertificateDocument:
        """Resolve a QR token to the data needed to serve its PDF (RF-15).

        Shares token validation/audit/scan-count with `by_token`; the result is
        internal and never serialized to the public JSON API.
        """
        return self._resolve_token(token, ip).document

    def order_document_by_token(self, token: str, ip: str = "") -> CertificateDocument:
        """PDF firmado de la orden bajo la que se emitió el certificado (RN-26.21)."""
        document = self._resolve_token(token, ip).document
        if not document.order_pdf_uri:
            raise DomainError("not_found")
        return document

    def _resolve_token(self, token: str, ip: str = "") -> _TokenLookup:
        lookup = self._cache.get_or_load(
            "token",
            token,
            lambda: self._load_token(token),
            is_negative=lambda result: result.token_id is None,
        )

        if lookup.token_id is None:
            self._record("verify_by_qr", "VerificationToken", None, ip, "not_found")
            raise DomainError("token_not_found")

        if self._is_expired(lookup.expires_at):
            self._record(
                "verify_by_qr", "VerificationToken", lookup.token_id, ip, "expired"
            )
            raise DomainError("token_expired")

        self._tokens.increment_scan_count(lookup.token_id)
        self._record("verify_by_qr", "VerificationToken", lookup.token_id, ip, "ok")
        return lookup

    def _load_dni(self, dni: str) -> _DniLookup:
        person = self._persons.find_by_dni(dni)
        if person is None:
            return _DniLookup(person_id=None, summaries=())
        certificates = self._certificates.list_by_person_dni(dni)
        return _DniLookup(
            person_id=person.id,
            summaries=tuple(self._to_summary(c) for c in certificates),
        )

    def _load_token(self, token: str) -> _TokenLookup:
        verification_token = self._tokens.find_by_token(token)
        if verification_token is None:
            return _TokenLookup(token_id=None)
        certificate = verification_token.certificate
        order_view, (order_uri, order_sha, order_code) = self._order_info(certificate)
        return _TokenLookup(
            token_id=verification_token.id,
            expires_at=verification_token.expires_at,
            view=replace(self._to_view(certificate), order=order_view),
            document=replace(
                self._to_document(certificate),
                order_pdf_uri=order_uri,
                order_pdf_sha256=order_sha,
                order_code=order_code,
            ),
        )

    def _record(
        self,
        action: str,
        entity_type: str,
        entity_id: Any,
        ip: str,
        result: str,
        **extra: Any,
    ) -> None:
        metadata = {"ip": ip, "result": result}
        metadata.update(extra)
        self._audit.create(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            metadata=metadata,
        )

    @staticmethod
    def _is_expired(expires_at: datetime | None) -> bool:
        return expires_at is not None and expires_at < datetime.now(UTC)

    @staticmethod
    def _to_summary(certificate: Any) -> CertificateSummary:
        snapshot = getattr(certificate, "data_snapshot", None) or {}
        system_fields = snapshot.get("system_fields") or {}
        return CertificateSummary(
            certificate_type_name=VerificationService._type_name(certificate),
            certificate_code=system_fields.get("certificate_code", ""),
            issued_at=certificate.issued_at,
            status="revoked" if certificate.is_revoked else "issued",
            token=certificate.verification_token.token,
        )

    @staticmethod
    def _to_view(certificate: Any) -> CertificateView:
        revocation = getattr(certificate, "revocation", None)
        return CertificateView(
            certificate_type_name=VerificationService._type_name(certificate),
            issued_at=certificate.issued_at,
            status="revoked" if revocation is not None else "issued",
            revoked_at=revocation.revoked_at if revocation is not None else None,
            revocation_reason=revocation.reason if revocation is not None else None,
        )

    @staticmethod
    def _to_document(certificate: Any) -> CertificateDocument:
        revocation = getattr(certificate, "revocation", None)
        return CertificateDocument(
            certificate_id=certificate.id,
            pdf_uri=certificate.pdf_uri,
            status="revoked" if revocation is not None else "issued",
            pdf_sha256=certificate.pdf_sha256 or "",
        )

    @staticmethod
    def _type_name(certificate: Any) -> str:
        return certificate.template_version.template.certificate_type.name

    # --- Orden firmada (RN-26.21, RN-26.28) ---------------------------------------------

    def _order_repo(self) -> Any:
        if self._orders_port is None:
            self._orders_port = get_repository("issuance_order")
        return self._orders_port

    def _storage(self) -> Any:
        if self._storage_port is None:
            self._storage_port = get_repository("storage")
        return self._storage_port

    def _order_info(self, certificate: Any) -> tuple[SignedOrderView | None, tuple[str, str, str]]:
        """Resumen público de la orden y, si es publicable, `(uri, sha256, código)` de su PDF."""
        order_id = getattr(certificate, "order_id", None)
        if order_id is None:
            return None, ("", "", "")
        orders = self._order_repo()
        order = orders.get(order_id)
        slots = {slot["number"]: slot["role"] for slot in orders.slots(order_id)}
        signatures = orders.signatures(order_id)
        signers = tuple(
            OrderSigner(
                name=row["signer_name"],
                role=slots.get(row["slot_number"], ""),
                signed_at=row["signed_at"],
            )
            for row in signatures
        )
        uri, sha = orders.latest_pdf(order_id)
        publishable = not signature_has_sensitive_metadata(self._storage().get(uri))
        view = SignedOrderView(
            code=order.code,
            required_signatures=order.required_signatures,
            signed=len(signatures),
            signers=signers,
            proof_valid=self._proof_is_valid(certificate, order, orders.leaves(order_id)),
            signed_pdf_available=publishable,
        )
        return view, ((uri, sha, order.code) if publishable else ("", "", order.code))

    @staticmethod
    def _proof_is_valid(certificate: Any, order: Any, leaves: list[dict[str, Any]]) -> bool:
        """Recalcula la pertenencia al lote firmado; cualquier dato mal formado da False."""
        try:
            index = certificate.order_leaf_index
            committed = next(row["leaf"] for row in leaves if row["index"] == index)
            return verify_inclusion(
                bytes.fromhex(committed),
                index,
                order.participants_count,
                [bytes.fromhex(item) for item in certificate.order_proof],
                bytes.fromhex(order.data_root),
            )
        except (StopIteration, TypeError, ValueError):
            return False
