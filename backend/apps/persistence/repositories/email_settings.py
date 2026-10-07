from apps.persistence.models import EmailSettings


class DjangoEmailSettingsRepository:
    """EmailSettings singleton repository backed by the Django ORM."""

    def get(self) -> EmailSettings | None:
        return EmailSettings.objects.first()

    def save(self, settings_obj: EmailSettings) -> EmailSettings:
        settings_obj.save()
        return settings_obj
