from django.conf import settings
from django.db import models

from apps.domain.crypto.fernet import decrypt as _decrypt
from apps.domain.crypto.fernet import encrypt as _encrypt

from .base import TimeStampedModel


class EmailSettings(TimeStampedModel):
    """Configuración SMTP singleton con password cifrado (RF-22, INV-12).

    El `password` nunca se guarda en claro: `password_encrypted` se cifra con
    Fernet (ADR-021) y se descifra solo en memoria.
    """

    id = models.SmallIntegerField(primary_key=True, default=1)
    host = models.CharField(max_length=255, blank=True, default="")
    port = models.PositiveIntegerField(default=587)
    username = models.CharField(max_length=255, blank=True, default="")
    password_encrypted = models.TextField(blank=True, default="")
    from_name = models.CharField(max_length=255, blank=True, default="")
    from_email = models.EmailField(max_length=255, blank=True, default="")
    use_tls = models.BooleanField(default=True)

    class Meta:
        db_table = "email_settings"
        verbose_name = "Configuración SMTP"
        verbose_name_plural = "Configuración SMTP"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(id=1), name="ck_email_settings_singleton"
            ),
        ]

    def __str__(self) -> str:
        return f"email_settings(configured={self.configured})"

    @property
    def password(self) -> str:
        if not self.password_encrypted:
            return ""
        return _decrypt(self.password_encrypted, settings.FERNET_KEYS)

    def set_password(self, raw: str) -> None:
        self.password_encrypted = (
            _encrypt(raw, settings.FERNET_KEYS) if raw else ""
        )

    @property
    def configured(self) -> bool:
        return bool(
            self.host
            and self.username
            and self.password_encrypted
            and self.from_email
        )
