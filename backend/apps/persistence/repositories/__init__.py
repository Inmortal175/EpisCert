"""Django implementations of the domain repository ports."""
from .audit_log import DjangoAuditLogRepository
from .certificate import DjangoCertificateRepository
from .certificate_revocation import DjangoCertificateRevocationRepository
from .certificate_type import DjangoCertificateTypeRepository
from .email_log import DjangoEmailLogRepository
from .email_settings import DjangoEmailSettingsRepository
from .enrollment import DjangoEnrollmentRepository
from .enrollment_batch import DjangoEnrollmentBatchRepository
from .field_definition import DjangoFieldDefinitionRepository
from .issuance_order import DjangoIssuanceOrderRepository
from .person import DjangoPersonRepository
from .person_enrollment import DjangoPersonEnrollmentRepository
from .signer import DjangoSignerRepository
from .template import DjangoTemplateRepository
from .template_version import DjangoTemplateVersionRepository
from .unit_of_work import DjangoUnitOfWork
from .verification_token import DjangoVerificationTokenRepository

__all__ = [
    "DjangoAuditLogRepository",
    "DjangoCertificateRepository",
    "DjangoCertificateRevocationRepository",
    "DjangoCertificateTypeRepository",
    "DjangoEmailLogRepository",
    "DjangoEmailSettingsRepository",
    "DjangoEnrollmentBatchRepository",
    "DjangoEnrollmentRepository",
    "DjangoFieldDefinitionRepository",
    "DjangoIssuanceOrderRepository",
    "DjangoPersonEnrollmentRepository",
    "DjangoPersonRepository",
    "DjangoSignerRepository",
    "DjangoTemplateRepository",
    "DjangoTemplateVersionRepository",
    "DjangoUnitOfWork",
    "DjangoVerificationTokenRepository",
]
