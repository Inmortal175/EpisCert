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
            DjangoCertificateRepository,
            DjangoPersonEnrollmentRepository,
            DjangoPersonRepository,
            DjangoUnitOfWork,
            DjangoVerificationTokenRepository,
        )

        register_repository("person", DjangoPersonRepository())
        register_repository("certificate", DjangoCertificateRepository())
        register_repository("verification_token", DjangoVerificationTokenRepository())
        register_repository("person_enrollment", DjangoPersonEnrollmentRepository())
        register_repository("unit_of_work", DjangoUnitOfWork())

        type(self)._repositories_registered = True
