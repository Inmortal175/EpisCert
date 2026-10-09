"""Gmail SMTP sender (ADR-020)."""
from django.core.mail import EmailMessage, send_mail

from apps.persistence.models import EmailSettings


class GmailSmtpSender:
    """Adaptador `EmailSender` sobre SMTP de Gmail (`django.core.mail`)."""

    def send(
        self,
        *,
        to: str,
        subject: str,
        body: str,
        attachment: bytes | None = None,
        attachment_name: str | None = None,
    ) -> None:
        settings_obj = EmailSettings.objects.first()
        from_email = (
            settings_obj.from_email if settings_obj is not None else ""
        ) or "noreply@example.com"
        if attachment is None:
            send_mail(
                subject=subject,
                message=body,
                from_email=from_email,
                recipient_list=[to],
                fail_silently=False,
            )
            return
        message = EmailMessage(
            subject=subject,
            body=body,
            from_email=from_email,
            to=[to],
        )
        message.attach(
            attachment_name or "certificado.pdf",
            attachment,
            "application/pdf",
        )
        message.send(fail_silently=False)
