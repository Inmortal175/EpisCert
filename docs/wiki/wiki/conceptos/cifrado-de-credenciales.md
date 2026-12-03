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

## Riesgo abierto (verificado en código)

`backend/config/settings/base.py` define una clave de desarrollo por defecto
(`DEV_DEFAULT_FERNET_KEY`) que se usa si `DJANGO_FERNET_KEY` no está definida. El mismo
archivo define `SECRET_KEY = "insecure-dev-key"` por defecto. `prod.py` no falla al
arrancar si esas variables faltan. Hay que garantizar en el despliegue que las variables
estén definidas. Ver [[sintesis/seguridad-y-privacidad]] y [[sintesis/inconsistencias-detectadas]].

## Relacionado
- [[entidades/email-settings]] · [[conceptos/envio-de-email]] · [[conceptos/autenticacion-jwt]]
- [[fuentes/invariantes]] (INV-12)
