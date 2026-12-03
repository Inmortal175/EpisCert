"""Envío de certificados por email (RF-22, US-10, RF-25)."""
import logging
import math
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from apps.application.registry import get_repository
from apps.domain.email.certificate_email import (
    build_certificate_email_html,
    build_certificate_email_text,
)
from apps.domain.exceptions import DomainError
from apps.domain.institution.identity import InvalidTemplateError

logger = logging.getLogger(__name__)

WINDOWS: dict[str, timedelta] = {"minute": timedelta(minutes=1), "day": timedelta(days=1)}


@dataclass
class EmailBatchResult:
    sent: int
    skipped: int
    errors: int
    deferred: int = 0
    skipped_reasons: list[str] = field(default_factory=list)
    error_details: list[dict] = field(default_factory=list)
    # Solo si deferred > 0: ventana que agotó la cuota ("minute" | "day") y segundos hasta liberar un hueco.
    limit_window: str = ""
    retry_after: int = 0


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
        institution_repository: Any | None = None,
        theme_repository: Any | None = None,
    ) -> None:
        self._email_sender = email_sender or get_repository("email_sender")
        self._certificates = certificate_repository or get_repository("certificate")
        self._email_settings = email_settings_repository or get_repository("email_settings")
        self._email_logs = email_log_repository or get_repository("email_log")
        self._audit = audit_log_repository or get_repository("audit_log")
        self._config = config or get_repository("email_config")
        self._storage = storage or get_repository("storage")
        self._institution = institution_repository or get_repository("institution_settings")
        self._theme = theme_repository or get_repository("theme_settings")

    def send_batch(self, enrollment, *, force: bool = False) -> EmailBatchResult:
        settings_obj = self._email_settings.get()
        if settings_obj is None or not settings_obj.configured:
            raise DomainError("email_not_configured")

        # Fase 1: clasificar sin efectos (no escribe registros ni consume cuota).
        pending: list[tuple[Any, str, str | None]] = []
        for certificate in self._certificates.list_for_enrollment(enrollment.id):
            person = certificate.person_enrollment.person
            email = (person.email if person else "") or ""
            pending.append((certificate, email, self._skip_reason(certificate, email, force)))

        # Fase 2: cuota, una sola vez por lote y solo si hay algo que intentar.
        eligible = sum(1 for _, _, reason in pending if reason is None)
        budget, window = self._quota(datetime.now(UTC)) if eligible else (0, "minute")

        identity = self._institution.get()
        base_url = self._config.public_base_url()
        primary_color, has_logo = self._theme.email_branding()

        # Fase 3: ejecutar. Cada destinatario aislado. Solo los intentos que llegan a SMTP gastan cuota.
        sent = skipped = errors = deferred = smtp_attempts = 0
        skipped_reasons: set[str] = set()
        error_details: list[dict] = []

        for certificate, email, reason in pending:
            if reason is not None:
                skipped += 1
                skipped_reasons.add(reason)
                self._log(certificate, email, "skipped", reason=reason)
                continue

            # Render antes de la cuota: un fallo aquí nunca llega a SMTP y no la consume.
            person = certificate.person_enrollment.person
            verification_url = f"{base_url}/verify/{certificate.verification_token.token}"
            try:
                body = identity.render_certificate_email_body(
                    verification_url=verification_url,
                    full_name=person.full_name,
                )
            except InvalidTemplateError as exc:
                logger.exception("plantilla de correo inválida para el certificado %s", certificate.id)
                errors += 1
                error_details.append(self._error_detail(
                    certificate, email, "template_invalid",
                    "La plantilla del correo no se puede renderizar."))
                self._log(certificate, email, "error", reason="template_invalid", error=str(exc))
                continue

            # Cuota: si ya no cabe, queda diferido. No es fallo y no genera registro.
            if smtp_attempts >= budget:
                deferred += 1
                continue
            smtp_attempts += 1

            html_body = build_certificate_email_html(
                entity_name=identity.display_name,
                full_name=person.full_name,
                body_text=body,
                verification_url=verification_url,
                logo_url=f"{base_url}/api/v1/public/theme-settings/logo" if has_logo else None,
                primary_color=primary_color,
                contact=identity.contact,
            )
            text_body = build_certificate_email_text(
                entity_name=identity.display_name,
                full_name=person.full_name,
                body_text=body,
                verification_url=verification_url,
                contact=identity.contact,
            )
            try:
                self._email_sender.send(
                    to=email,
                    subject=identity.certificate_email_subject,
                    body=text_body,
                    html_body=html_body,
                    from_name=identity.display_name,
                )
            except Exception as exc:  # aislado por destinatario y registrado
                logger.exception("fallo el envio del certificado %s", certificate.id)
                errors += 1
                error_details.append(self._error_detail(certificate, email, "send_error", str(exc)))
                self._log(certificate, email, "error", reason="send_error", error=str(exc))
                continue

            sent += 1
            self._log(certificate, email, "sent", sent_at=datetime.now(UTC))

        self._audit.create(
            action="certificates_emailed",
            entity_type="Enrollment",
            entity_id=enrollment.id,
            metadata={"sent": sent, "skipped": skipped, "errors": errors, "deferred": deferred},
        )

        retry_after = self._retry_after(datetime.now(UTC), window) if deferred else 0
        return EmailBatchResult(
            sent=sent,
            skipped=skipped,
            errors=errors,
            deferred=deferred,
            skipped_reasons=sorted(skipped_reasons),
            error_details=error_details,
            limit_window=window if deferred else "",
            retry_after=retry_after,
        )

    def _skip_reason(self, certificate, email: str, force: bool) -> str | None:
        if not email:
            return "missing_email"
        if certificate.is_revoked:
            return "revoked"
        if not force and self._email_logs.exists_sent(certificate_id=certificate.id, email=email):
            return "already_sent"
        return None

    def _quota(self, now: datetime) -> tuple[int, str]:
        """Intentos SMTP que caben y la ventana más restrictiva. Empate: minuto. Nunca lanza."""
        minute_left = self._config.rate_limit_per_min() - self._email_logs.count_smtp_attempts_since(
            now - WINDOWS["minute"])
        day_left = self._config.rate_limit_per_day() - self._email_logs.count_smtp_attempts_since(
            now - WINDOWS["day"])
        if minute_left <= day_left:
            return max(0, minute_left), "minute"
        return max(0, day_left), "day"

    def _retry_after(self, now: datetime, window: str) -> int:
        """Segundos hasta que sale de la ventana el intento más antiguo (así entra un envío nuevo)."""
        span = WINDOWS[window]
        oldest = self._email_logs.oldest_smtp_attempt_since(now - span)
        if oldest is None:
            return 1
        return max(1, math.ceil((oldest + span - now).total_seconds()))

    @staticmethod
    def _error_detail(certificate, email: str, code: str, message: str) -> dict:
        return {"certificate_id": str(certificate.id), "email": email, "code": code, "message": message}

    def _log(self, certificate, email: str, status: str, *, reason: str = "",
             error: str = "", sent_at=None) -> None:
        self._email_logs.create(
            certificate_id=certificate.id,
            email=email or "",
            status=status,
            reason=reason,
            error=error,
            sent_at=sent_at,
        )
