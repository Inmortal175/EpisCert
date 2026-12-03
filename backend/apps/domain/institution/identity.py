"""Identidad institucional: validación, render de correo y metadatos del PDF (RF-25). Sin Django."""
import re
from dataclasses import dataclass
from string import Formatter

from apps.domain.email.certificate_email import EmailContact
from apps.domain.exceptions import DomainError
from apps.domain.rendering.composers.metadata import PdfMetadata

DEFAULT_ENTITY_NAME = "Sistema de Generación de Certificados"
DEFAULT_PDF_AUTHOR = "Certificate System"
DEFAULT_PDF_PRODUCER = "Certificate System"
DEFAULT_CERTIFICATE_EMAIL_SUBJECT = "Tu certificado está disponible"
DEFAULT_CERTIFICATE_EMAIL_BODY = (
    "Puede verificar la autenticidad de su certificado en el siguiente enlace.\n{verification_url}"
)

MAX_ENTITY_NAME = 150
MAX_PDF_AUTHOR = 120
MAX_EMAIL_SUBJECT = 150
MAX_EMAIL_BODY = 2000
MAX_CONTACT_EMAIL = 254
MAX_CONTACT_PHONE = 30
MAX_WEBSITE = 200
MAX_ADDRESS = 200
ALLOWED_BODY_PLACEHOLDERS = frozenset({"entity_name", "full_name", "verification_url"})
REQUIRED_BODY_PLACEHOLDER = "verification_url"

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
_EMAIL_FORMAT = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_FORMAT = re.compile(r"^\+?[0-9 ()\-.]+$")
_WEBSITE_FORMAT = re.compile(r"^https?://\S+$")
_SAMPLE_VALUES = {"entity_name": "Entidad", "full_name": "Persona", "verification_url": "http://x/verify/t"}


class InvalidTemplateError(Exception):
    """La plantilla no se puede renderizar (lo lanza el render si llega sin validar)."""


@dataclass(frozen=True)
class InstitutionIdentity:
    entity_name: str = ""
    pdf_author: str = ""
    certificate_email_subject: str = DEFAULT_CERTIFICATE_EMAIL_SUBJECT
    certificate_email_body: str = DEFAULT_CERTIFICATE_EMAIL_BODY
    contact_email: str = ""
    contact_phone: str = ""
    website: str = ""
    address: str = ""

    @property
    def display_name(self) -> str:
        return self.entity_name or DEFAULT_ENTITY_NAME

    @property
    def contact(self) -> EmailContact:
        return EmailContact(
            email=self.contact_email,
            phone=self.contact_phone,
            website=self.website,
            address=self.address,
        )

    @property
    def effective_pdf_author(self) -> str:
        return self.pdf_author or DEFAULT_PDF_AUTHOR

    def pdf_metadata(self) -> PdfMetadata:
        return PdfMetadata(author=self.effective_pdf_author, producer=DEFAULT_PDF_PRODUCER)

    def render_certificate_email_body(self, *, full_name: str, verification_url: str) -> str:
        return render_certificate_email_body(
            self.certificate_email_body,
            entity_name=self.display_name,
            full_name=full_name,
            verification_url=verification_url,
        )


def _reject_control_chars(value: str, code: str, message: str) -> None:
    if _CONTROL_CHARS.search(value):
        raise DomainError(code, message)


def validate_entity_name(value: str) -> str:
    cleaned = (value or "").strip()
    if len(cleaned) > MAX_ENTITY_NAME:
        raise DomainError("entity_name_too_long",
                          f"El nombre de la entidad no puede superar {MAX_ENTITY_NAME} caracteres.")
    _reject_control_chars(cleaned, "entity_name_invalid_characters",
                          "El nombre de la entidad contiene caracteres no permitidos.")
    return cleaned


def validate_pdf_author(value: str) -> str:
    cleaned = (value or "").strip()
    if len(cleaned) > MAX_PDF_AUTHOR:
        raise DomainError("pdf_author_too_long",
                          f"El autor del PDF no puede superar {MAX_PDF_AUTHOR} caracteres.")
    _reject_control_chars(cleaned, "pdf_author_invalid_characters",
                          "El autor del PDF contiene caracteres no permitidos.")
    return cleaned


def validate_contact_email(value: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    _reject_control_chars(cleaned, "contact_invalid_characters",
                          "Los datos de contacto no pueden contener caracteres de control.")
    if len(cleaned) > MAX_CONTACT_EMAIL or not _EMAIL_FORMAT.match(cleaned):
        raise DomainError("contact_email_invalid", "El correo de contacto no es válido.")
    return cleaned


def validate_contact_phone(value: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    _reject_control_chars(cleaned, "contact_invalid_characters",
                          "Los datos de contacto no pueden contener caracteres de control.")
    if len(cleaned) > MAX_CONTACT_PHONE or not _PHONE_FORMAT.match(cleaned):
        raise DomainError("contact_phone_invalid",
                          "El teléfono solo puede tener números, espacios y los signos + - ( ) .")
    return cleaned


def validate_website(value: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    _reject_control_chars(cleaned, "contact_invalid_characters",
                          "Los datos de contacto no pueden contener caracteres de control.")
    if len(cleaned) > MAX_WEBSITE or not _WEBSITE_FORMAT.match(cleaned):
        raise DomainError("website_invalid",
                          "El sitio web debe empezar por http:// o https://.")
    return cleaned


def validate_address(value: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    _reject_control_chars(cleaned, "contact_invalid_characters",
                          "Los datos de contacto no pueden contener caracteres de control.")
    if len(cleaned) > MAX_ADDRESS:
        raise DomainError("address_too_long",
                          f"La dirección no puede superar {MAX_ADDRESS} caracteres.")
    return cleaned


def validate_certificate_email_subject(value: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        raise DomainError("email_subject_required", "El asunto del correo es obligatorio.")
    if len(cleaned) > MAX_EMAIL_SUBJECT:
        raise DomainError("email_subject_too_long",
                          f"El asunto del correo no puede superar {MAX_EMAIL_SUBJECT} caracteres.")
    _reject_control_chars(cleaned, "email_subject_invalid_characters",
                          "El asunto del correo no puede contener saltos de línea.")
    return cleaned


def validate_certificate_email_body(value: str) -> str:
    body = (value or "").strip()
    if not body:
        raise DomainError("email_body_required", "El cuerpo del correo es obligatorio.")
    if len(body) > MAX_EMAIL_BODY:
        raise DomainError("email_body_too_long",
                          f"El cuerpo del correo no puede superar {MAX_EMAIL_BODY} caracteres.")
    fields = _parse_fields(body)
    if REQUIRED_BODY_PLACEHOLDER not in fields:
        raise DomainError("email_body_missing_verification_url",
                          "El cuerpo del correo debe incluir el marcador {verification_url}.")
    unknown = fields - ALLOWED_BODY_PLACEHOLDERS
    if unknown:
        raise DomainError("email_body_unknown_placeholder",
                          "Marcador no permitido en el correo: "
                          + ", ".join("{" + name + "}" for name in sorted(unknown)) + ".")
    # Prueba de render con valores de muestra: si algo falla aquí, no llega al envío.
    try:
        render_certificate_email_body(body, **_SAMPLE_VALUES)
    except InvalidTemplateError as exc:
        raise DomainError("email_body_invalid_format",
                          "El cuerpo del correo tiene un marcador mal formado.") from exc
    return body


def _parse_fields(template: str) -> set[str]:
    """Devuelve los nombres de campo. Rechaza campos vacíos o posicionales, conversiones y especificadores."""
    names: set[str] = set()
    try:
        parsed = list(Formatter().parse(template))
    except ValueError as exc:
        raise DomainError("email_body_invalid_format",
                          "El cuerpo del correo tiene llaves sin cerrar o mal formadas.") from exc
    for _literal, name, spec, conversion in parsed:
        if name is None:
            continue  # texto literal
        if name == "" or name.isdigit():
            raise DomainError("email_body_unknown_placeholder",
                              "Marcador no permitido en el correo: use solo nombres como {verification_url}.")
        if conversion is not None or spec:
            raise DomainError("email_body_invalid_format",
                              "Los marcadores del correo no admiten conversiones ni formatos.")
        names.add(name)
    return names


def render_certificate_email_body(template: str, *, entity_name: str,
                                  full_name: str, verification_url: str) -> str:
    """Sustituye marcadores. str.format no reevalúa los valores sustituidos."""
    try:
        return template.format(entity_name=entity_name, full_name=full_name,
                               verification_url=verification_url)
    except (KeyError, IndexError, ValueError) as exc:
        raise InvalidTemplateError(str(exc)) from exc
