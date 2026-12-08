---
title: "Cifrado de credenciales SMTP (Fernet)"
type: concepto
tags: [cifrado, fernet, smtp, secretos, singleton]
source: ["docs/adr/ADR-021-smtp-credential-encryption.md", "backend/config/settings/base.py", "backend/config/settings/prod.py", "backend/apps/domain/crypto/fernet.py", "backend/apps/persistence/models/email_settings.py"]
---

# Cifrado de credenciales SMTP (Fernet)

La contraseña de la cuenta de correo (App Password) se guarda **cifrada** (INV-12,
RNF-40), con Fernet (ADR-021).

## Cómo funciona

- Clave maestra de 32 bytes en la variable de entorno `DJANGO_FERNET_KEY`. Nunca va en el repositorio (RNF-28).
- `EmailSettings.password_encrypted` guarda el texto cifrado.
- El descifrado ocurre **solo en memoria**: al construir la conexión SMTP (`build_smtp_connection`).
- `password` es **write-only** en la API. `GET /email-settings` devuelve `configured` y metadatos no sensibles, nunca la contraseña.

## Singleton

`EmailSettings` tiene una sola fila: `id = SmallIntegerField(primary_key=True, default=1)`
y `CheckConstraint(id = 1)` (`ck_email_settings_singleton`).

## Claves por defecto

`base.py` define claves de desarrollo por defecto, pero `prod.py` no arranca sin
`SECRET_KEY`, `JWT_SIGNING_KEY` y `DJANGO_FERNET_KEY` (T-237).

## Relacionado
- [[entidades/email-settings]] · [[conceptos/envio-de-email]] · [[conceptos/autenticacion-jwt]]
- [[fuentes/invariantes]] (INV-12)
