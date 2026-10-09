"""ThemeSettings singleton para configuración de tema visual (RF-24, INV-13)."""
from django.core.validators import RegexValidator
from django.db import models

from .base import TimeStampedModel


class ThemeSettings(TimeStampedModel):
    """Configuración de tema visual singleton: color primario + logo.

    El `primary_color` nunca se cifra (no es secreto como EmailSettings.password).
    El `logo_asset` es un FK opcional a Asset que sirve vía un endpoint público acotado
    (`GET /public/theme-settings/logo`), nunca como un ID arbitrario en el URL.
    """

    id = models.SmallIntegerField(primary_key=True, default=1)
    primary_color = models.CharField(
        max_length=7,
        default="#2563eb",
        validators=[
            RegexValidator(
                regex=r"^#[0-9A-Fa-f]{6}$",
                message="El color debe ser un código hex válido (#RRGGBB).",
                code="invalid_hex",
            )
        ],
        help_text="Color primario en formato hex (#RRGGBB), ej: #2563eb",
    )
    logo_asset = models.ForeignKey(
        "Asset",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        help_text="Logo opcional para la interfaz (imagen subida como asset kind=logo)",
    )

    class Meta:
        db_table = "theme_settings"
        verbose_name = "Configuración de tema"
        verbose_name_plural = "Configuración de tema"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(id=1),
                name="ck_theme_settings_singleton",
            ),
        ]

    def __str__(self) -> str:
        return f"theme_settings(primary_color={self.primary_color})"
