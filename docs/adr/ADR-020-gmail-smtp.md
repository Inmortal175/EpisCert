# ADR-020 — Envío de certificados por email vía Gmail SMTP

**Estado**: Aceptado
**Fecha**: 2026-10-07
**Decisores**: Arquitecto, Dev backend, Devops
**Requisitos afectados**: RF-22, RNF-39
**Controles ISO 27001**: A.5.14

---

## Contexto

Necesitamos enviar por email los certificados ya emitidos a los participantes,
con un **enlace de verificación** (sin adjuntar el PDF). El volumen esperado es
bajo/medio (decenas a cientos por promoción). Se busca una solución simple y
suficiente para v1, que no obligue a montar infraestructura de correo.

## Opciones consideradas

### Opción A — Gmail SMTP + App Password ✅
- **Pro**: mínima configuración; sin OAuth; funciona con `django.core.mail`.
- **Contra**: límites de Gmail; deliverability dependiente de Google; la
  credencial debe cifrarse (ADR-021).
- **Veredicto**: ✅ Aceptada.

### Opción B — Gmail API + OAuth2
- **Pro**: sin App Password; límites algo mayores; mejor control de scopes.
- **Contra**: flujo OAuth2, refresh tokens y consentimiento; más complejo.
- **Veredicto**: ⚠️ Camino de salida si se superan límites o se requiere
  dominio propio.

### Opción C — Proveedor transaccional (SendGrid/SES)
- **Pro**: escalable; métricas de entrega; plantillas.
- **Contra**: costo, otro proveedor, configuración de dominio (SPF/DKIM).
- **Veredicto**: ⚠️ Camino de salida para alto volumen.

## Decisión

**Opción A**: Gmail **SMTP + App Password**.

- Host `smtp.gmail.com`, puerto `587`, **STARTTLS**.
- Credenciales (usuario + App Password) guardadas cifradas (ADR-021).
- Envío con `django.core.mail`; **timeout de 30 s**, **3 reintentos con backoff
  exponencial** por destinatario.
- Errores por destinatario **aislados** (no abortan el lote).
- El correo **no adjunta el PDF** (RN-22.5): incluye el enlace
  `{PUBLIC_BASE_URL}/verify/{token}`.
- Respeta el rate limit de envío (RNF-39, configurable por env).

## Consecuencias

### Positivas
- Sin OAuth ni infraestructura adicional.
- Suficiente para el volumen de v1.

### Negativas
- **Límites de Gmail**: ≈ **500 envíos/día** (cuenta personal) y ≈ **2 000/día**
  (Google Workspace). Superarlos implica esperar el reinicio o migrar de opción.
- Deliverability fuera de control directo.

### Neutras
- El PDF no se adjunta; el correo lleva el enlace `/verify/{token}` (menos PII,
  menos peso, estado en tiempo real).

## Camino de salida

Migrar a **Gmail API + OAuth2** (opción B) o a **proveedor transaccional**
(opción C) si: (a) se superan ~500/día de forma sostenida, (b) se requiere
dominio propio, o (c) se necesitan métricas de entrega. El servicio de envío se
diseña tras un puerto (`EmailSender`) para permitir el reemplazo sin tocar el
caso de uso.

## Implementación

- Puerto `apps/domain/email/email_sender.py` (`EmailSender`).
- Adaptador `apps/infrastructure/email/gmail_sender.py` (`GmailSmtpSender`,
  `smtp.gmail.com`).
- `EmailSettings` (singleton cifrado, ADR-021) provee las credenciales.
- `EmailSendingService` orquesta: selecciona `issued`, resuelve email, compone el
  enlace, envía, registra `EmailLog` (INV-10) y `AuditLog`.
- Rate limiting configurable: `EMAIL_RATE_LIMIT_PER_MIN`,
  `EMAIL_RATE_LIMIT_PER_DAY` (RNF-39).
- Celery (fase 2) solo si el volumen lo requiere; en fase 1, síncrono con
  timeout.

## Migración

- Crear `EmailSettings` + credencial de prueba (`POST /email-settings/test`).
- No requiere migración de datos existentes.

## Referencias
- RF-22, US-10, RNF-39, ADR-021, INV-10.
- Gmail: límites de envío SMTP.
