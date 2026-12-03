"""Datos de contacto de la identidad institucional: validación pura (RF-25, RN-25.12)."""
import pytest

from apps.domain.exceptions import DomainError
from apps.domain.institution.identity import (
    InstitutionIdentity,
    validate_address,
    validate_contact_email,
    validate_contact_phone,
    validate_website,
)

pytestmark = pytest.mark.rf("RF-25")


def test_identity_contact_fields_are_blank_by_default():
    identity = InstitutionIdentity()

    assert (identity.contact_email, identity.contact_phone, identity.website, identity.address) == ("", "", "", "")


def test_validate_contact_email_accepts_valid_address():
    assert validate_contact_email(" informes@unsch.edu.pe ") == "informes@unsch.edu.pe"


def test_validate_contact_email_accepts_blank():
    assert validate_contact_email("") == ""


@pytest.mark.parametrize("value", ["no-es-correo", "a@b", "a b@c.pe"])
def test_validate_contact_email_rejects_malformed_address(value):
    with pytest.raises(DomainError) as exc:
        validate_contact_email(value)

    assert exc.value.code == "contact_email_invalid"


def test_validate_contact_email_rejects_more_than_254_characters():
    with pytest.raises(DomainError) as exc:
        validate_contact_email("a" * 250 + "@x.pe")

    assert exc.value.code == "contact_email_invalid"


def test_validate_contact_phone_accepts_international_format():
    assert validate_contact_phone("+51 (66) 312-345") == "+51 (66) 312-345"


@pytest.mark.parametrize("value", ["abc", "066 <b>312</b>"])
def test_validate_contact_phone_rejects_letters_and_markup(value):
    with pytest.raises(DomainError) as exc:
        validate_contact_phone(value)

    assert exc.value.code == "contact_phone_invalid"


def test_validate_website_accepts_https_url():
    assert validate_website("https://unsch.edu.pe") == "https://unsch.edu.pe"


@pytest.mark.parametrize("value", ["unsch.edu.pe", "javascript:alert(1)", "ftp://unsch.edu.pe"])
def test_validate_website_rejects_non_http_urls(value):
    with pytest.raises(DomainError) as exc:
        validate_website(value)

    assert exc.value.code == "website_invalid"


def test_validate_address_rejects_more_than_200_characters():
    with pytest.raises(DomainError) as exc:
        validate_address("c" * 201)

    assert exc.value.code == "address_too_long"


def test_validate_address_rejects_control_characters():
    with pytest.raises(DomainError) as exc:
        validate_address("Av. Central\r\nBcc: x@example.com")

    assert exc.value.code == "contact_invalid_characters"
