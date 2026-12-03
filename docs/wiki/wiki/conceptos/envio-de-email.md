---
title: "Envío de certificados por email"
type: concepto
tags: [email, smtp, gmail, envio, log, rate-limit]
source: ["docs/adr/ADR-020-gmail-smtp.md", "docs/spec/02-use-cases.md", "backend/apps/application/email_sending/service.py", "backend/apps/infrastructure/email/smtp.py", "backend/apps/infrastructure/email/gmail_sender.py", "backend/config/settings/base.py"]
---

# Envío de certificados por email

El administrador envía a cada participante un correo con el enlace de verificación
de su certificado (US-10, RF-22). Los certificados se envían por enlace, **no** como
adjunto (RN-22.5).

## Decisión (ADR-020)

Gmail por SMTP con App Password. Host `smtp.gmail.com`, puerto `587`, STARTTLS.
Timeout de 30 s y 3 reintentos con backoff exponencial por destinatario. Un error en
un destinatario no aborta el lote.

## Cómo funciona

1. `POST /enrollments/{id}/send-emails` llama a `EmailSendingService.send_batch(enrollment, force=False)`.
2. Por cada `PersonEnrollment` emitida con email, se arma el correo con el enlace `{PUBLIC_BASE_URL}/verify/{token}`.
3. `GmailSmtpSender.send` envía usando `build_smtp_connection` (`infrastructure/email/smtp.py`), que toma host, puerto, usuario, TLS y la contraseña **descifrada** de `EmailSettings`. Antes se usaba la configuración global de Django; la corrección está en la iteración T-121.
4. Cada intento genera una fila en `EmailLog` (ver abajo).
5. `EmailBatchResult` resume enviados y fallidos.

## Límites

| Límite | Default | Variable |
|---|---|---|
| Por minuto | 30 | `EMAIL_RATE_LIMIT_PER_MIN` |
| Por día | 500 | `EMAIL_RATE_LIMIT_PER_DAY` |

(RNF-39). El parámetro `force` de `send_batch` controla el reenvío; su regla exacta no se verificó en esta pasada.

## Registro inmutable (INV-10, RNF-41)

`EmailLog` guarda `certificate`, `email`, `status`, `reason`, `error`, `sent_at` y
`created_at`. Es insert-only: el repositorio no actualiza filas y hay un trigger de base
de datos que lo impide (migración `0010_emaillog_immutable`). Se consulta en
`GET /email-logs` y `GET /email-logs/{id}`. La pantalla que lo muestra no se verificó.

## Configuración

`/admin/settings/email` muestra el formulario `email-settings-form`. `POST
/email-settings/test` prueba la conexión con las credenciales guardadas. La contraseña
se guarda cifrada ([[conceptos/cifrado-de-credenciales]]). En desarrollo, el servicio
`mailhog` de Compose captura los correos.

## Relacionado
- [[entidades/email-log]] · [[entidades/email-settings]]
- [[conceptos/cifrado-de-credenciales]] · [[conceptos/verificacion-publica]]
- [[fuentes/requisitos-funcionales]] (RF-22)
