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
        from django.db import InterfaceError, OperationalError

        from apps.application.registry import register_repository
        from apps.infrastructure.cache import RedisVerificationCache
        from apps.infrastructure.cache.signals import connect_invalidation_signals
        from apps.infrastructure.celery.queue import CeleryIssuanceQueue
        from apps.infrastructure.email import (
            DjangoEmailConfigProvider,
            GmailSmtpSender,
        )
        from apps.infrastructure.storage import LocalFilesystemStorage

        register_repository("storage", LocalFilesystemStorage())
        register_repository("verification_cache", RedisVerificationCache())
        register_repository("issuance_queue", CeleryIssuanceQueue())
        # Callable: se lee en cada uso para respetar cambios de settings.
        register_repository(
            "issuance_async_threshold", lambda: settings.ISSUANCE_ASYNC_THRESHOLD
        )
        register_repository(
            "infrastructure_errors", (OSError, OperationalError, InterfaceError)
        )
        connect_invalidation_signals()
        register_repository("public_base_url", settings.PUBLIC_BASE_URL)
        register_repository("email_sender", GmailSmtpSender())
        register_repository("email_config", DjangoEmailConfigProvider())

        type(self)._registered = True
