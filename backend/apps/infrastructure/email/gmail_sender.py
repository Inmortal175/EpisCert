"""Gmail SMTP sender (ADR-020)."""
from email.utils import formataddr

from django.core.mail import EmailMultiAlternatives

from apps.persistence.models import EmailSettings

from .smtp import build_smtp_connection


class GmailSmtpSender:
    """Adaptador `EmailSender` sobre SMTP de Gmail (`django.core.mail`).

    El remitente muestra el nombre de la entidad (`from_name`, RN-25.10). Si no se
    indica, se usa el nombre configurado en EmailSettings.
    """

    def send(
        self,
        *,
        to: str,
        subject: str,
        body: str,
        html_body: str | None = None,
        from_name: str | None = None,
    ) -> None:
        settings_obj = EmailSettings.objects.first()
        from_email = settings_obj.from_email if settings_obj else ""
        display_name = from_name or (settings_obj.from_name if settings_obj else "")
        if display_name and from_email:
            from_email = formataddr((display_name, from_email))
        from_email = from_email or "noreply@example.com"

        message = EmailMultiAlternatives(
            subject=subject,
            body=body,
            from_email=from_email,
            to=[to],
            connection=build_smtp_connection(settings_obj),
        )
        if html_body:
            message.attach_alternative(html_body, "text/html")
        message.send(fail_silently=False)
