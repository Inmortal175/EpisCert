"""Parte de texto plano del correo de certificado (RF-22, RF-25, RN-25.16). Pruebas puras."""
import re

import pytest

from apps.domain.email.certificate_email import EmailContact, build_certificate_email_text

URL = "http://localhost:3000/verify/abc123"


def _text(**overrides):
    params = {
        "entity_name": "Universidad Demo",
        "full_name": "Ana Pérez",
        "body_text": f"Puede verificar su certificado en el siguiente enlace.\n{URL}",
        "verification_url": URL,
        "contact": EmailContact(email="informes@demo.edu.pe", phone="+51 66 312345",
                                website="https://demo.edu.pe", address="Av. Central 100"),
    }
    params.update(overrides)
    return build_certificate_email_text(**params)


@pytest.mark.rf("RF-22")
def test_text_greets_participant_and_includes_verification_link_once():
    text = _text()

    assert text.startswith("Hola Ana Pérez,")
    assert text.count(URL) == 1


@pytest.mark.rf("RF-25")
def test_text_includes_non_empty_contact_data_with_labels():
    text = _text()

    assert "Correo: informes@demo.edu.pe" in text
    assert "Teléfono: +51 66 312345" in text
    assert "Web: https://demo.edu.pe" in text
    assert "Dirección: Av. Central 100" in text


@pytest.mark.rf("RF-25")
def test_text_omits_contact_lines_that_are_empty():
    text = _text(contact=EmailContact(email="informes@demo.edu.pe"))

    assert "Correo: informes@demo.edu.pe" in text
    assert "Teléfono:" not in text
    assert "Web:" not in text


@pytest.mark.rf("RF-25")
def test_text_has_no_html_markup():
    text = _text()

    assert not re.search(r"<[a-zA-Z/][^>]*>", text)


@pytest.mark.rf("RF-25")
def test_text_keeps_values_unescaped():
    text = _text(contact=EmailContact(address="Centro & Campus"))

    assert "Dirección: Centro & Campus" in text
    assert "&amp;" not in text
