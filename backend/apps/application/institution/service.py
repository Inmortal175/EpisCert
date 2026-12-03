"""Casos de uso de la identidad institucional (RF-25)."""
from apps.application.registry import get_repository
from apps.domain.email.certificate_email import build_certificate_email_html
from apps.domain.institution.identity import (
    InstitutionIdentity,
    validate_address,
    validate_certificate_email_body,
    validate_certificate_email_subject,
    validate_contact_email,
    validate_contact_phone,
    validate_entity_name,
    validate_pdf_author,
    validate_website,
)

# Datos de muestra de la vista previa: nunca salen de este caso de uso (RN-25.14).
PREVIEW_FULL_NAME = "Persona de ejemplo"
PREVIEW_TOKEN = "vista-previa"


class InstitutionSettingsService:
    def __init__(self, repository=None, theme_repository=None, config=None) -> None:
        self._repo = repository or get_repository("institution_settings")
        self._theme = theme_repository or get_repository("theme_settings")
        self._config = config or get_repository("email_config")

    def get(self) -> InstitutionIdentity:
        return self._repo.get()

    def update(self, **fields: str) -> InstitutionIdentity:
        return self._repo.save(self._validated(**fields))

    def preview(self, **fields: str) -> str:
        """HTML del correo de certificado con el borrador. No guarda ni envía nada (RN-25.14)."""
        identity = self._validated(**fields)
        base_url = self._config.public_base_url()
        verification_url = f"{base_url}/verify/{PREVIEW_TOKEN}"
        primary_color, has_logo = self._theme.email_branding()
        return build_certificate_email_html(
            entity_name=identity.display_name,
            full_name=PREVIEW_FULL_NAME,
            body_text=identity.render_certificate_email_body(
                full_name=PREVIEW_FULL_NAME, verification_url=verification_url),
            verification_url=verification_url,
            logo_url=f"{base_url}/api/v1/public/theme-settings/logo" if has_logo else None,
            primary_color=primary_color,
            contact=identity.contact,
        )

    @staticmethod
    def _validated(
        *,
        entity_name: str,
        pdf_author: str,
        certificate_email_subject: str,
        certificate_email_body: str,
        contact_email: str = "",
        contact_phone: str = "",
        website: str = "",
        address: str = "",
    ) -> InstitutionIdentity:
        return InstitutionIdentity(
            entity_name=validate_entity_name(entity_name),
            pdf_author=validate_pdf_author(pdf_author),
            certificate_email_subject=validate_certificate_email_subject(certificate_email_subject),
            certificate_email_body=validate_certificate_email_body(certificate_email_body),
            contact_email=validate_contact_email(contact_email),
            contact_phone=validate_contact_phone(contact_phone),
            website=validate_website(website),
            address=validate_address(address),
        )
