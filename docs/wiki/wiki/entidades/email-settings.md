---
title: "EmailSettings (Configuración de correo)"
type: entidad
tags: [entidad, modelo, email, smtp, singleton, cifrado]
source: ["backend/apps/persistence/models/email_settings.py", "docs/adr/ADR-021-smtp-credential-encryption.md", "docs/spec/01-invariants.md"]
---

# `EmailSettings` (Configuración de correo)

Configuración SMTP de la cuenta que envía los certificados. Es un **singleton**: solo
existe una fila, con `id = 1` (INV-12, `ck_email_settings_singleton`).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `id` | entero pequeño, clave | Siempre `1`. |
| `host` | texto ≤ 255 | Por ejemplo, `smtp.gmail.com`. |
| `port` | entero positivo | Por defecto `587`. |
| `username` | texto ≤ 255 | Cuenta. |
| `password_encrypted` | texto | App Password cifrada con Fernet ([[conceptos/cifrado-de-credenciales]]). |
| `from_name` | texto ≤ 255 | Nombre del remitente. |
| `from_email` | correo ≤ 255 | Dirección del remitente. |
| `use_tls` | booleano | Por defecto `true` (STARTTLS). |
| `created_at`, `updated_at` | fechas | |

## Reglas

- La contraseña es **write-only** en la API. `GET /email-settings` no la devuelve; solo indica `configured`.
- `POST /email-settings/test` prueba la conexión con los datos guardados.

## Operaciones

- `/admin/settings/email` (formulario `email-settings-form`).
- API: `/email-settings`, `/email-settings/test`.

## Relacionado
- [[conceptos/envio-de-email]] · [[entidades/email-log]] · [[conceptos/cifrado-de-credenciales]]
