"""Repositorio de tema visual (RF-24): color y logo para los correos."""
from apps.domain.email.certificate_email import DEFAULT_PRIMARY_COLOR
from apps.persistence.models import ThemeSettings


class DjangoThemeSettingsRepository:
    def email_branding(self) -> tuple[str, bool]:
        """(color primario, hay logo subido). El logo por defecto no se incrusta en el correo."""
        row = ThemeSettings.objects.filter(id=1).first()
        if row is None:
            return DEFAULT_PRIMARY_COLOR, False
        return row.primary_color, row.logo_asset_id is not None
