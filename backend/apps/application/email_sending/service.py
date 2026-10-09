"""Envío de certificados por email (RF-22, US-10)."""
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError

logger = logging.getLogger(__name__)


@dataclass
class EmailBatchResult:
    sent: int
    skipped: int
    errors: int
    skipped_reasons: list[str] = field(default_factory=list)
    error_details: list[dict] = field(default_factory=list)


class EmailSendingService:
    """Envía por email los certificados `issued` de una promoción."""

    def __init__(
        self,
        *,
        email_sender: Any | None = None,
        certificate_repository: Any | None = None,
        email_settings_repository: Any | None = None,
        email_log_repository: Any | None = None,
        audit_log_repository: Any | None = None,
        config: Any | None = None,
        storage: Any | None = None,
    ) -> None:
        self._email_sender = email_sender or get_repository("email_sender")
        self._certificates = certificate_repository or get_repository("certificate")
        self._email_settings = (
            email_settings_repository or get_repository("email_settings")
        )
        self._email_logs = email_log_repository or get_repository("email_log")
        self._audit = audit_log_repository or get_repository("audit_log")
        self._config = config or get_repository("email_config")
        self._storage = storage or get_repository("storage")

    def send_batch(self, enrollment, *, force: bool = False) -> EmailBatchResult:
        settings_obj = self._email_settings.get()
        if settings_obj is None or not settings_obj.configured:
            raise DomainError("email_not_configured")

        limit = self._config.rate_limit_per_min()
        base_url = self._config.public_base_url()
        certificates = self._certificates.list_for_enrollment(enrollment.id)

        sent = skipped = errors = 0
        skipped_reasons: set[str] = set()
        error_details: list[dict] = []
        emitted = 0

        for certificate in certificates:
            person = certificate.person_enrollment.person
            email = person.email
            token = certificate.verification_token.token

            if emitted >= limit:
                errors += 1
                error_details.append(
                    {
                        "certificate_id": str(certificate.id),
                        "email": email or None,
                        "code": "rate_limit_exceeded",
                        "message": "Límite de envío alcanzado.",
                    }
                )
                self._log(certificate, email, "error", reason="rate_limit_exceeded")
                continue

            if not email:
                skipped += 1
                skipped_reasons.add("missing_email")
                self._log(certificate, email, "skipped", reason="missing_email")
                continue

            if certificate.is_revoked:
                skipped += 1
                skipped_reasons.add("revoked")
                self._log(certificate, email, "skipped", reason="revoked")
                continue

            if not force and self._email_logs.exists_sent(
                certificate_id=certificate.id, email=email
            ):
                skipped += 1
                skipped_reasons.add("already_sent")
                self._log(certificate, email, "skipped", reason="already_sent")
                continue

            try:
                attachment = self._read_pdf(certificate)
                send_kwargs: dict[str, Any] = {
                    "to": email,
                    "subject": "Tu certificado está disponible",
                    "body": (
                        "Tu certificado está disponible para su verificación en: "
                        f"{base_url}/verify/{token}"
                    ),
                }
                if attachment is not None:
                    send_kwargs["attachment"] = attachment
                    send_kwargs["attachment_name"] = f"certificado-{certificate.id}.pdf"
                self._email_sender.send(**send_kwargs)
                sent += 1
                emitted += 1
                self._log(
                    certificate, email, "sent", sent_at=datetime.now(UTC)
                )
            except Exception as exc:  # error por destinatario: aislado
                errors += 1
                error_details.append(
                    {
                        "certificate_id": str(certificate.id),
                        "email": email,
                        "code": "send_error",
                        "message": str(exc),
                    }
                )
                self._log(certificate, email, "error", error=str(exc))

        self._audit.create(
            action="certificates_emailed",
            entity_type="Enrollment",
            entity_id=enrollment.id,
            metadata={"sent": sent, "skipped": skipped, "errors": errors},
        )

        return EmailBatchResult(
            sent=sent,
            skipped=skipped,
            errors=errors,
            skipped_reasons=sorted(skipped_reasons),
            error_details=error_details,
        )

    def _read_pdf(self, certificate) -> bytes | None:
        """Return the certificate PDF bytes, or None when unavailable."""
        pdf_uri = getattr(certificate, "pdf_uri", None)
        if not pdf_uri:
            return None
        try:
            return self._storage.get(pdf_uri)
        except Exception:  # archivo ausente/URI no soportada: se envía sin adjunto
            logger.warning(
                "no se pudo leer el PDF del certificado %s", certificate.id
            )
            return None

    def _log(
        self,
        certificate,
        email: str,
        status: str,
        *,
        reason: str = "",
        error: str = "",
        sent_at=None,
    ) -> None:
        self._email_logs.create(
            certificate_id=certificate.id,
            email=email or "",
            status=status,
            reason=reason,
            error=error,
            sent_at=sent_at,
        )
