from django.apps import AppConfig


class InfrastructureConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.infrastructure"
    label = "infrastructure"
    verbose_name = "Infraestructura"
    _registered = False

    def ready(self) -> None:
        if type(self)._registered:
            return

        from django.conf import settings

        from apps.application.registry import register_repository
        from apps.infrastructure.storage import LocalFilesystemStorage

        register_repository("storage", LocalFilesystemStorage())
        register_repository("public_base_url", settings.PUBLIC_BASE_URL)

        type(self)._registered = True
