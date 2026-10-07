"""Gmail SMTP sender (ADR-020)."""
from django.core.mail import send_mail

from apps.persistence.models import EmailSettings


class GmailSmtpSender:
    """Adaptador `EmailSender` sobre SMTP de Gmail (`django.core.mail`)."""

    def send(self, *, to: str, subject: str, body: str) -> None:
        settings_obj = EmailSettings.objects.first()
        from_email = (
            settings_obj.from_email if settings_obj is not None else ""
        ) or "noreply@example.com"
        send_mail(
            subject=subject,
            message=body,
            from_email=from_email,
            recipient_list=[to],
            fail_silently=False,
        )
