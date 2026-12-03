"""Plantillas del correo de certificado: HTML y texto plano (RF-22, RN-22.5, RN-25.13, RN-25.16, RN-25.17).

Dominio puro, sin Django. El HTML usa tablas, estilos en línea y un bloque <style> solo
para la adaptación a móvil (los clientes que lo ignoran muestran la versión de escritorio).
Todo dato variable se escapa en HTML; el color del tema se valida antes de usarlo.
"""
import html
import re
from dataclasses import dataclass

DEFAULT_PRIMARY_COLOR = "#2563eb"
_HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
PREHEADER = "Verifique su certificado en un clic y compruebe su autenticidad."
AUTO_MESSAGE = "Mensaje automático. Verifique la autenticidad del certificado en el enlace."


@dataclass(frozen=True)
class EmailContact:
    """Datos de contacto del pie del correo (RN-25.12, RN-25.13). Vacío = no se muestra."""

    email: str = ""
    phone: str = ""
    website: str = ""
    address: str = ""


def _safe_color(value: str) -> str:
    return value if _HEX_COLOR.match(value or "") else DEFAULT_PRIMARY_COLOR


def _contact_fields(contact: EmailContact | None) -> list[tuple[str, str]]:
    """Pares (etiqueta, valor) de los datos no vacíos. Misma fuente para HTML y texto."""
    if contact is None:
        return []
    candidates = (("Correo", contact.email), ("Teléfono", contact.phone),
                  ("Web", contact.website), ("Dirección", contact.address))
    return [(label, value) for label, value in candidates if value]


def _contact_rows(contact: EmailContact | None, color: str) -> str:
    """Una línea etiquetada por dato de contacto. Correo y web son enlaces."""
    rows = []
    for label, value in _contact_fields(contact):
        if label == "Correo":
            shown = f'<a href="mailto:{html.escape(value, quote=True)}" style="color:{color};">{html.escape(value)}</a>'
        elif label == "Web":
            shown = f'<a href="{html.escape(value, quote=True)}" style="color:{color};">{html.escape(value)}</a>'
        else:
            shown = html.escape(value)
        rows.append(f'<div style="margin:0 0 4px;"><span style="color:#9ca3af;">{label}:</span> {shown}</div>')
    return "".join(rows)


def _paragraphs(body_text: str, verification_url: str) -> str:
    """Párrafos del cuerpo configurado, sin el enlace (el botón lo reemplaza)."""
    lines = (line.strip() for line in body_text.replace(verification_url, "").splitlines())
    return "".join(
        f'<p style="margin:0 0 16px;font-size:15px;line-height:1.6;color:#374151;">{html.escape(line)}</p>'
        for line in lines
        if line
    )


def _header_content(logo_url: str | None, entity: str) -> str:
    """Logo subido, si existe. Sin logo (el SVG por defecto no lo muestran los clientes de correo): el nombre."""
    if logo_url:
        return f'<img src="{html.escape(logo_url, quote=True)}" alt="{entity}" height="44" style="display:inline-block;max-height:44px;border:0;outline:none;">'
    return f'<span style="font-size:20px;font-weight:bold;color:#ffffff;">{entity}</span>'


_MOBILE_STYLE = """<style>
@media (max-width:600px) {
  .card { width:100% !important; border-radius:0 !important; }
  .pad { padding-left:20px !important; padding-right:20px !important; }
}
</style>"""


def build_certificate_email_html(
    *,
    entity_name: str,
    full_name: str,
    body_text: str,
    verification_url: str,
    logo_url: str | None,
    primary_color: str,
    contact: EmailContact | None = None,
) -> str:
    color = _safe_color(primary_color)
    entity = html.escape(entity_name)
    name = html.escape(full_name)
    url = html.escape(verification_url, quote=True)
    contact_block = _contact_rows(contact, color)
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<title>{entity}</title>
{_MOBILE_STYLE}
</head>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:Arial,Helvetica,sans-serif;color:#111827;">
<span style="display:none;max-height:0;overflow:hidden;">{PREHEADER}</span>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6;padding:32px 12px;">
<tr><td align="center">
<table class="card" role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border-radius:12px;overflow:hidden;">
<tr>
<td class="pad" align="center" style="background:{color};padding:28px 24px;">
{_header_content(logo_url, entity)}
</td>
</tr>
<tr>
<td class="pad" style="padding:32px 36px 8px;">
<h1 style="margin:0 0 16px;font-size:22px;line-height:1.3;color:#111827;">Su certificado está disponible</h1>
<p style="margin:0 0 16px;font-size:15px;line-height:1.6;color:#374151;">Hola <strong>{name}</strong>,</p>
{_paragraphs(body_text, verification_url)}
</td>
</tr>
<tr>
<td class="pad" align="center" style="padding:8px 36px 28px;">
<a href="{url}" style="display:inline-block;background:{color};color:#ffffff;text-decoration:none;font-weight:bold;font-size:15px;padding:14px 28px;border-radius:8px;">Verificar certificado</a>
</td>
</tr>
<tr>
<td class="pad" style="padding:0 36px 32px;font-size:13px;line-height:1.6;color:#6b7280;">
<p style="margin:0 0 8px;">Si el botón no funciona, copie este enlace en su navegador:</p>
<p style="margin:0;word-break:break-all;"><a href="{url}" style="color:{color};">{url}</a></p>
</td>
</tr>
<tr>
<td class="pad" align="center" style="background:#f9fafb;padding:20px 36px;font-size:12px;line-height:1.6;color:#9ca3af;">
<strong style="color:#6b7280;">{entity}</strong><br>
{contact_block}
<div style="margin:12px 0 0;">{AUTO_MESSAGE}</div>
</td>
</tr>
</table>
</td></tr>
</table>
</body>
</html>
"""


def build_certificate_email_text(
    *,
    entity_name: str,
    full_name: str,
    body_text: str,
    verification_url: str,
    contact: EmailContact | None = None,
) -> str:
    """Parte de texto plano del mismo correo (RN-25.16). Nunca contiene etiquetas HTML."""
    paragraphs = [line.strip() for line in body_text.replace(verification_url, "").splitlines() if line.strip()]
    lines = [f"Hola {full_name},", "", *paragraphs, "", f"Verificar certificado: {verification_url}", "",
             "--", entity_name]
    lines += [f"{label}: {value}" for label, value in _contact_fields(contact)]
    lines += ["", AUTO_MESSAGE]
    return "\n".join(lines) + "\n"
