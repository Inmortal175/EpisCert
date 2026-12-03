"""Identidad institucional: validación y render del correo (RF-25). Pruebas puras."""
import pytest

from apps.domain.exceptions import DomainError
from apps.domain.institution.identity import (
    DEFAULT_CERTIFICATE_EMAIL_BODY,
    render_certificate_email_body,
    validate_certificate_email_body,
    validate_certificate_email_subject,
    validate_entity_name,
)


@pytest.mark.rf("RF-25")
def test_validate_entity_name_rejects_too_long_with_spanish_message():
    with pytest.raises(DomainError) as exc:
        validate_entity_name("x" * 151)
    assert exc.value.code == "entity_name_too_long"
    assert "150" in str(exc.value)


@pytest.mark.rf("RF-25")
def test_validate_entity_name_accepts_blank_to_use_neutral_default():
    assert validate_entity_name("   ") == ""


@pytest.mark.rf("RF-25")
def test_validate_email_subject_rejects_line_break_header_injection():
    with pytest.raises(DomainError) as exc:
        validate_certificate_email_subject("Hola\r\nBcc: x@example.com")
    assert exc.value.code == "email_subject_invalid_characters"


@pytest.mark.rf("RF-25")
def test_validate_email_body_requires_verification_url():
    with pytest.raises(DomainError) as exc:
        validate_certificate_email_body("Hola, gracias.")
    assert exc.value.code == "email_body_missing_verification_url"


@pytest.mark.rf("RF-25")
def test_validate_email_body_rejects_unknown_placeholder():
    with pytest.raises(DomainError) as exc:
        validate_certificate_email_body("{verification_url} {dni}")
    assert exc.value.code == "email_body_unknown_placeholder"


@pytest.mark.rf("RF-25")
def test_validate_email_body_rejects_unbalanced_braces():
    with pytest.raises(DomainError) as exc:
        validate_certificate_email_body("{verification_url")
    assert exc.value.code == "email_body_invalid_format"


@pytest.mark.rf("RF-25")
@pytest.mark.parametrize("template", ["Revise {verification_url} {}", "Revise {0} {verification_url}"])
def test_validate_email_body_rejects_empty_or_positional_field(template):
    with pytest.raises(DomainError) as exc:
        validate_certificate_email_body(template)
    assert exc.value.code == "email_body_unknown_placeholder"


@pytest.mark.rf("RF-25")
@pytest.mark.parametrize("template", [
    "Revise {verification_url!z}",
    "Revise {verification_url:>{full_name}}",
])
def test_validate_email_body_rejects_conversion_or_format_spec(template):
    with pytest.raises(DomainError) as exc:
        validate_certificate_email_body(template)
    assert exc.value.code == "email_body_invalid_format"


@pytest.mark.rf("RF-25")
def test_validate_email_body_accepts_only_renderable_templates():
    body = validate_certificate_email_body(
        "Hola {full_name}, revise {verification_url} en {entity_name}."
    )
    rendered = render_certificate_email_body(
        body, entity_name="X", full_name="Ana", verification_url="http://u/verify/t"
    )
    assert rendered.endswith("en X.")


@pytest.mark.rf("RF-25")
def test_render_certificate_email_body_does_not_reinterpret_values():
    rendered = render_certificate_email_body(
        DEFAULT_CERTIFICATE_EMAIL_BODY,
        entity_name="Instituto {x}",
        full_name="Ana",
        verification_url="http://localhost:3000/verify/abc",
    )
    assert rendered.endswith("http://localhost:3000/verify/abc")
