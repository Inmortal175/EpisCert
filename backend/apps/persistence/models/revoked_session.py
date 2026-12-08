from django.db import models

from .base import UUIDModel


class RevokedSession(UUIDModel):
    """Sesión cerrada: sus tokens dejan de valer aunque no hayan expirado (RF-19).

    Vive en PostgreSQL y no en Redis: perder o expulsar una entrada reactivaría
    un token revocado.
    """

    session_id = models.CharField(max_length=64, unique=True)
    # Pasada esta fecha ningún token de la sesión es válido y la fila se borra.
    expires_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "revoked_session"
        verbose_name = "Sesión revocada"
        verbose_name_plural = "Sesiones revocadas"

    def __str__(self) -> str:
        return f"revoked_session({self.session_id})"
