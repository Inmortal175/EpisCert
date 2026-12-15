from django.apps import AppConfig


def _build_issuance_queue(settings):
    """Adaptador de la cola según `ISSUANCE_QUEUE` (RN-09.18)."""
    if settings.ISSUANCE_QUEUE == "cloudflare":
        from apps.infrastructure.cloudflare_queue import CloudflareIssuanceQueue

        return CloudflareIssuanceQueue(
            settings.CF_ACCOUNT_ID, settings.CF_QUEUE_ID, settings.CF_QUEUES_API_TOKEN
        )
    from apps.infrastructure.celery.queue import CeleryIssuanceQueue

    return CeleryIssuanceQueue()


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
        from apps.infrastructure.email import (
            DjangoEmailConfigProvider,
            GmailSmtpSender,
        )
        from apps.infrastructure.storage.factory import build_storage

        register_repository("storage", build_storage(settings))
        register_repository("verification_cache", RedisVerificationCache())
        register_repository("issuance_queue", _build_issuance_queue(settings))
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
        from apps.infrastructure.signing.certificate_trust import DirectoryCertificateTrust
        from apps.infrastructure.signing.pades_verifier import PadesOrderSignatureVerifier

        register_repository("order_signature_verifier", PadesOrderSignatureVerifier())
        register_repository(
            "certificate_trust",
            DirectoryCertificateTrust(
                roots_dir=settings.SIGNING_TRUST_ROOTS_DIR,
                crl_dir=settings.SIGNING_CRL_DIR,
                allow_fetching=settings.SIGNING_FETCH_REVOCATION,
                tsl_path=settings.SIGNING_TSL_PATH if settings.SIGNING_TSL_SIGNER_CERT else None,
                tsl_signer_cert_path=settings.SIGNING_TSL_SIGNER_CERT or None,
                revocation_attempts=settings.SIGNING_REVOCATION_ATTEMPTS,
            ),
        )

        type(self)._registered = True
