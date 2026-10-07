# ADR-021 — Cifrado de credenciales SMTP

**Estado**: Aceptado
**Fecha**: 2026-10-07
**Decisores**: Arquitecto, Dev backend, Devops
**Requisitos afectados**: RF-22, RNF-40, INV-12
**Controles ISO 27001**: A.8.24, A.5.17

---

## Contexto

La App Password de Gmail (ADR-020) es un **secreto** que permite enviar correo
en nombre de la cuenta. Debe almacenarse **cifrado en reposo**, nunca en claro,
ni en logs, ni en respuestas de API. Además, la configuración SMTP debe ser
**única** (singleton) para evitar configuraciones divergentes.

## Opciones consideradas

### Opción A — Texto plano
- **Pro**: trivial.
- **Contra**: compromete la credencial ante cualquier fuga de BD/backup.
- **Veredicto**: ❌ Rechazada.

### Opción B — Fernet (AES-128-CBC + HMAC-SHA256) ✅
- **Pro**: cifrado **autenticado** (confidencialidad + integridad); API simple
  (`cryptography.fernet`); clave de 32 bytes; soporta rotación con `MultiFernet`.
- **Contra**: es AES-128 (no AES-256); gestión manual de la clave maestra.
- **Veredicto**: ✅ Aceptada.

### Opción C — AES-256-GCM
- **Pro**: AES-256 y autenticado.
- **Contra**: implementación y manejo de nonce a mano; más superficie de error.
- **Veredicto**: ⚠️ Alternativa si se exige AES-256 explícito.

### Opción D — Secret manager (Vault/SSM) sin persistir en BD
- **Pro**: la credencial no vive en la BD.
- **Contra**: infraestructura adicional; fuera del alcance de v1.
- **Veredicto**: ⚠️ Evolución futura.

## Decisión

**Opción B**: **Fernet** con clave maestra de **32 bytes** inyectada por env
`DJANGO_FERNET_KEY` (nunca en el repo; ver RNF-28).

- `EmailSettings` es **singleton**: `id = SmallIntegerField(primary_key=True,
  default=1)` + `CheckConstraint(id=1)`.
- El campo `password` es **write-only** (se guarda `password_encrypted`); el
  `GET /email-settings` expone solo `configured` y metadatos no sensibles.
- El descifrado ocurre solo en memoria (modelo) o al construir el
  `SmtpEmailSender`.

## Consecuencias

### Positivas
- Confidencialidad + integridad de la credencial (HMAC detecta manipulación).
- Configuración única y consistente.

### Negativas
- **Rotación de la clave maestra** es manual.
- Si se pierde `DJANGO_FERNET_KEY`, la credencial no se puede descifrar (se
  reconfigura).

### Neutras
- Fernet usa AES-128-CBC; si se requiere AES-256, evaluar opción C.

## Rotación de la clave maestra (3 pasos)

1. **Añadir**: generar la nueva clave y configurar `MultiFernet([nueva, vieja])`
   (descifra con ambas; cifra siempre con la primera).
2. **Re-cifrar**: job one-off que descifra `password_encrypted` y lo vuelve a
   cifrar con la nueva clave.
3. **Eliminar**: retirar la clave vieja; dejar `MultiFernet([nueva])`.

Cadencia sugerida: anual o ante sospecha de compromiso. El proceso no expone
claves en logs.

### Origen de la clave maestra
- **Dev**: variable local en `.env` (`DJANGO_FERNET_KEY`), nunca en el repo.
- **Prod**: **secret manager** (o env inyectada por el orquestador). La app solo
  la lee en runtime; rotarla no requiere redeploy de código.

## Implementación

- `apps/domain/crypto/fernet.py`: utilidades **puras** (`build_fernet`,
  `encrypt`, `decrypt`) que reciben la lista de claves (no leen Django), para
  poder usarse desde `persistence` e `infrastructure` sin romper capas.
- `apps/infrastructure/crypto/fernet.py`: adaptador que lee
  `settings.FERNET_KEYS` y devuelve `MultiFernet`.
- Modelo `EmailSettings` con `password_encrypted`; property `password` y
  `set_password()` (el modelo usa las utilidades puras de `domain`).
- `EmailSettingsWriteSerializer`: `password` write-only; sin `password` en read.
- Tests: `test_email_settings_password_encrypted`,
  `test_email_settings_singleton`, `test_email_settings_rotation`,
  `test_get_email_settings_does_not_expose_password`.

## Migración

- Nueva tabla `EmailSettings` (migración aditiva). Sin datos previos.

## Referencias
- RF-22, RNF-40, INV-12, ADR-020, RNF-28.
- `cryptography.fernet` (Fernet spec).
