"""Plantilla HTML del correo de certificado (RF-22, RN-22.5, T-225). Pruebas puras."""
import pytest

from apps.domain.email.certificate_email import EmailContact, build_certificate_email_html

URL = "http://localhost:3000/verify/abc123"
LOGO = "http://localhost:3000/api/v1/public/theme-settings/logo"


def _html(**overrides):
    params = {
        "entity_name": "Universidad Demo",
        "full_name": "Ana Pérez",
        "body_text": f"Tu certificado está disponible para su verificación en: {URL}",
        "verification_url": URL,
        "logo_url": LOGO,
        "primary_color": "#113d9c",
    }
    params.update(overrides)
    return build_certificate_email_html(**params)


@pytest.mark.rf("RF-22")
def test_html_has_verification_button_with_the_link():
    html = _html()

    assert f'href="{URL}"' in html
    assert "Verificar certificado" in html


@pytest.mark.rf("RF-22")
def test_html_shows_institution_logo_and_name():
    html = _html()

    assert f'src="{LOGO}"' in html
    assert 'alt="Universidad Demo"' in html


@pytest.mark.rf("RF-22")
def test_html_escapes_participant_name():
    html = _html(full_name="<script>alert(1)</script>")

    assert "<script>" not in html
    assert "&lt;script&gt;" in html


@pytest.mark.rf("RF-25")
def test_html_footer_shows_contact_data_as_links_and_text():
    html = _html(contact=EmailContact(
        email="informes@unsch.edu.pe",
        phone="+51 66 312345",
        website="https://unsch.edu.pe",
        address="Av. Independencia 123, Ayacucho",
    ))

    assert 'href="mailto:informes@unsch.edu.pe"' in html
    assert "+51 66 312345" in html
    assert 'href="https://unsch.edu.pe"' in html
    assert "Av. Independencia 123, Ayacucho" in html


@pytest.mark.rf("RF-25")
def test_html_footer_escapes_contact_data():
    html = _html(contact=EmailContact(address="<b>Centro</b>"))

    assert "<b>Centro</b>" not in html
    assert "&lt;b&gt;Centro&lt;/b&gt;" in html


@pytest.mark.rf("RF-25")
def test_html_omits_contact_block_when_no_contact_data():
    html = _html(contact=EmailContact())

    assert "mailto:" not in html
    assert "Av." not in html


@pytest.mark.rf("RF-22")
def test_html_uses_primary_color_for_button():
    assert "#113d9c" in _html()


@pytest.mark.rf("RF-22")
def test_html_falls_back_to_default_color_when_color_is_unsafe():
    html = _html(primary_color="red;}</style><script>")

    assert "</style><script>" not in html
    assert "#2563eb" in html


@pytest.mark.rf("RF-22")
def test_html_shows_the_url_only_in_link_places():
    html = _html()

    assert html.count(URL) == 3  # href del botón, href del enlace de respaldo y su texto


@pytest.mark.rf("RF-22")
def test_html_without_logo_shows_entity_name_as_text_header():
    """Sin logo subido (solo SVG por defecto, que los clientes de correo no muestran) va el nombre."""
    html = _html(logo_url=None)

    assert "<img" not in html
    assert "Universidad Demo</span>" in html


@pytest.mark.rf("RF-25")
def test_html_labels_each_contact_item():
    html = _html(contact=EmailContact(email="informes@demo.edu.pe", phone="+51 66 312345",
                                      website="https://demo.edu.pe", address="Av. Central 100"))

    assert "Correo:" in html
    assert "Teléfono:" in html
    assert "Web:" in html
    assert "Dirección:" in html


@pytest.mark.rf("RF-25")
def test_html_has_preheader_that_summarises_the_email():
    html = _html()

    assert "Verifique su certificado" in html
    assert "display:none" in html


@pytest.mark.rf("RF-25")
def test_html_is_responsive_for_narrow_screens():
    html = _html()

    assert "@media (max-width:600px)" in html
    assert 'name="viewport"' in html
    assert "max-width:560px" in html
