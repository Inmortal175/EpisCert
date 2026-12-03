"""Conexión SMTP construida con las credenciales guardadas (RF-22, RN-22.11)."""
from django.conf import settings
from django.core.mail import get_connection


def build_smtp_connection(settings_obj):
    """Abre la conexión con host, puerto, usuario, contraseña, TLS y timeout de `EmailSettings`.

    No usa `EMAIL_HOST`/`EMAIL_BACKEND` globales: esas apuntan a Mailhog en dev.
    El timeout (RN-22.10, ADR-020) evita que un SMTP lento bloquee el lote.
    """
    return get_connection(
        host=settings_obj.host,
        port=settings_obj.port,
        username=settings_obj.username,
        password=settings_obj.password,
        use_tls=settings_obj.use_tls,
        fail_silently=False,
        timeout=settings.EMAIL_TIMEOUT,
    )
