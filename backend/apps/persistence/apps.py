from django.apps import AppConfig


class PersistenceConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.persistence"
    label = "persistence"
    verbose_name = "Persistencia"
    _repositories_registered = False

    def ready(self) -> None:
        if type(self)._repositories_registered:
            return

        from apps.application.registry import register_repository
        from apps.persistence.repositories import (
            DjangoAuditLogRepository,
            DjangoCertificateRepository,
            DjangoCertificateRevocationRepository,
            DjangoCertificateTypeRepository,
            DjangoEmailLogRepository,
            DjangoEmailSettingsRepository,
            DjangoEnrollmentBatchRepository,
            DjangoEnrollmentRepository,
            DjangoFieldDefinitionRepository,
            DjangoIssuanceOrderRepository,
            DjangoPersonEnrollmentRepository,
            DjangoPersonRepository,
            DjangoSignerRepository,
            DjangoTemplateRepository,
            DjangoTemplateVersionRepository,
            DjangoUnitOfWork,
            DjangoVerificationTokenRepository,
        )

        register_repository("person", DjangoPersonRepository())
        register_repository("certificate", DjangoCertificateRepository())
        register_repository(
            "certificate_type", DjangoCertificateTypeRepository()
        )
        register_repository(
            "certificate_revocation", DjangoCertificateRevocationRepository()
        )
        register_repository("verification_token", DjangoVerificationTokenRepository())
        register_repository("person_enrollment", DjangoPersonEnrollmentRepository())
        register_repository("enrollment_batch", DjangoEnrollmentBatchRepository())
        register_repository("enrollment", DjangoEnrollmentRepository())
        register_repository("field_definition", DjangoFieldDefinitionRepository())
        register_repository("email_log", DjangoEmailLogRepository())
        register_repository("signer", DjangoSignerRepository())
        register_repository("issuance_order", DjangoIssuanceOrderRepository())
        register_repository("email_settings", DjangoEmailSettingsRepository())
        register_repository("audit_log", DjangoAuditLogRepository())
        register_repository("template", DjangoTemplateRepository())
        register_repository("template_version", DjangoTemplateVersionRepository())
        register_repository("unit_of_work", DjangoUnitOfWork())
        from apps.persistence.repositories.session import DjangoSessionRepository

        register_repository("session", DjangoSessionRepository())
        from apps.persistence.repositories.institution_settings import (
            DjangoInstitutionSettingsRepository,
        )

        register_repository("institution_settings", DjangoInstitutionSettingsRepository())
        from apps.persistence.repositories.theme_settings import DjangoThemeSettingsRepository

        register_repository("theme_settings", DjangoThemeSettingsRepository())

        type(self)._repositories_registered = True
