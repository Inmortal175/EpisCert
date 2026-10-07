# Requisitos del Sistema — RF y RNF

**Convenciones**:
- **RF-NN**: Requisito Funcional. Numeración estable, no se reutiliza.
- **RNF-NN**: Requisito No Funcional. Numeración estable.
- **OBJ-NN**: Objetivo de negocio.
- **RN-NN.N**: Regla de negocio dentro de un RF.
- **Prioridad (MoSCoW)**: MUST / SHOULD / COULD / WON'T (por ahora).
- **Trazabilidad**: cada RF/RNF apunta a UC, US, INV y tests.
- Los RNF se clasifican según ISO/IEC 25010:2023.
- Los controles referenciados son de ISO/IEC 27001:2022, Anexo A.

**Regla de oro**: cada regla de negocio debe ser verificable con al menos un test.
Si una regla no puede expresarse como test, no es una regla: es una intención.

---

## Parte A — Objetivos de negocio

| ID | Objetivo | Métrica de éxito |
|---|---|---|
| OBJ-01 | Emitir certificados verificables y no falsificables | 0 certificados falsos detectados en auditoría |
| OBJ-02 | Permitir verificación pública sin fricción | Tiempo de verificación < 10s para el usuario final |
| OBJ-03 | Escalar a lotes grandes sin degradar UX | Emitir 5.000 certificados en < 30 min |
| OBJ-04 | Trazabilidad legal completa | 100% de emisiones y verificaciones auditadas |
| OBJ-05 | Reducir trabajo manual del administrador | Carga de 1.000 participantes en < 2 min |
| OBJ-06 | Preparar el sistema para certificación ISO 27001:2022 | Cumplir controles A.5, A.8, A.9, A.12 del Anexo A |

---

## Parte B — Requisitos Funcionales

### RF-01 — Gestión de tipos de certificado

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe permitir al Administrador crear, consultar, actualizar y desactivar tipos de certificado (`CertificateType`), con nombre, descripción y estado activo. El `code` es **autogenerado** por el sistema. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Entradas** | `name`, `description` |
| **Salidas** | `CertificateType` persistido con `code` generado |
| **Reglas de negocio** | RN-01.1: `code` es **único y autogenerado** con formato `CT-{YYYY}-{NNNN}` (año de creación + secuencia anual, sin race conditions) (ADR-019).<br>RN-01.2: el cliente **no** envía `code`; si lo envía, se ignora (asignación server-side).<br>RN-01.3: no se puede eliminar un tipo con emisiones; solo desactivar. |
| **Controles ISO 27001** | A.8.11 |
| **Trazabilidad** | UC-01, US-09, INV-11, ADR-019 |
| **Tests** | `test_create_certificate_type_generates_code`, `test_certificate_type_code_unique`, `test_certificate_type_deactivate` |

---

### RF-02 — Declaración de campos por tipo

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe permitir declarar `FieldDefinition` sobre un `CertificateType`, indicando `key`, `label`, `source`, `source_path`, `data_type` y `required`. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-02.1: `(certificate_type_id, key)` único.<br>RN-02.2: `source` ∈ {person, enrollment, system, literal}.<br>RN-02.3: `data_type` ∈ {text, number, date, bool}. |
| **Trazabilidad** | UC-01, US-09 |
| **Tests** | `test_field_definition_create`, `test_field_definition_unique_key`, `test_field_definition_source_enum` |

---

### RF-03 — Creación de promociones (Enrollment)

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe permitir crear una `Enrollment` (promoción) asociada a un `CertificateType`, con nombre y fecha de emisión. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-03.1: una `Enrollment` nace en estado `draft`.<br>RN-03.2: `issue_date` puede ser nula (se fija al emitir). |
| **Trazabilidad** | UC-02, US-01 |
| **Tests** | `test_enrollment_create`, `test_enrollment_initial_status_draft` |

---

### RF-04 — Carga de participantes desde Excel

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe procesar un archivo `.xlsx`, mapear sus columnas a `FieldDefinition`, resolver `Person` por DNI (upsert) y crear `PersonEnrollment` en estado `pending`, `error` o `skipped`. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Entradas** | Archivo `.xlsx`, mapeo columna→key |
| **Salidas** | `EnrollmentBatch` + `PersonEnrollment` |
| **Reglas de negocio** | RN-04.1: idempotente por SHA-256 del archivo.<br>RN-04.2: `Person` única por DNI (INV-05).<br>RN-04.3: `PersonEnrollment` único por `(enrollment, person)` (INV-04).<br>RN-04.4: una fila con error no aborta el lote.<br>RN-04.5: el archivo subido nunca se ejecuta; solo se parsea con openpyxl (previene macros).<br>RN-04.6: el archivo se almacena con nombre aleatorio (no el original) y se elimina tras N días. |
| **Trazabilidad** | UC-02, US-01, INV-04, INV-05 |
| **Tests** | `test_excel_ingestion_*`, `test_person_resolver_*` |

---

### RF-05 — Marcado de promoción como lista

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe permitir al Administrador marcar una `Enrollment` como `ready`, validando que exista al menos una `TemplateVersion` publicada y al menos un `PersonEnrollment` en `pending`. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-05.1: guards obligatorios (template publicada + personas pendientes).<br>RN-05.2: si guards fallan → `DomainError`. |
| **Trazabilidad** | UC-02, US-01 |
| **Tests** | `test_enrollment_mark_ready_*` |

---

### RF-06 — Diseño de plantilla

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe permitir crear `Template` y `TemplateVersion` en estado `draft`, asociando un PDF y posicionando `FieldPlacement` e `ImagePlacement` con coordenadas relativas. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-06.1: ratios en [0,1] y no exceden canvas (INV-03).<br>RN-06.2: coherencia de `certificate_type_id` (INV-09).<br>RN-06.3: una `TemplateVersion` nueva se clona desde la última publicada si existe.<br>RN-06.4: solo se aceptan PDFs con magic bytes `%PDF-`; nunca otros formatos renombrados.<br>RN-06.5: PDFs subidos se validan para no contener JavaScript embebido ni acciones automáticas. |
| **Trazabilidad** | UC-03, US-02, INV-03, INV-09 |
| **Tests** | `test_template_version_*`, `test_field_placement_*`, `test_image_placement_*`, `test_pdf_magic_bytes`, `test_pdf_no_embedded_js` |

---

### RF-07 — Formato de párrafo configurable

| Campo | Valor |
|---|---|
| **Descripción** | Cada `FieldPlacement` debe tener un `ParagraphFormat` con alineación, valign, fuente, tamaño, color, line-height, overflow, uppercase, prefix, suffix y date_format. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-07.1: `overflow` ∈ {clip, shrink, wrap}.<br>RN-07.2: si `overflow=shrink`, el render reduce el font antes de desbordar.<br>RN-07.3: `font_family` solo de una lista blanca de fuentes empaquetadas (determinismo). |
| **Trazabilidad** | UC-03, US-02 |
| **Tests** | `test_paragraph_format_*`, `test_renderer_overflow_shrink`, `test_font_family_whitelist` |

---

### RF-08 — Publicación inmutable de plantilla

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe permitir publicar una `TemplateVersion`, marcando `published_at` e impidiendo modificaciones posteriores a sus placements. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-08.1: publicar exige ≥1 `FieldPlacement`.<br>RN-08.2: publicar dos veces → error (INV-01).<br>RN-08.3: post-publicación, INSERT/UPDATE/DELETE sobre placements → error. |
| **Trazabilidad** | UC-04, US-03, INV-01 |
| **Tests** | `test_publish_*`, `test_immutability_after_publish_*` |

---

### RF-09 — Emisión de certificados por lote

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe emitir certificados para todos los `PersonEnrollment` en `pending` de una `Enrollment` en estado `ready`, generando `Certificate` + `VerificationToken` por cada uno. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-09.1: idempotente por `PersonEnrollment` (INV-06).<br>RN-09.2: errores por fila se aíslan.<br>RN-09.3: `data_snapshot` autodescriptivo (INV-08).<br>RN-09.4: render determinista.<br>RN-09.5: el PDF final incluye el QR inyectado antes de calcular el `pdf_sha256` final.<br>RN-09.6: si la inyección del QR falla, el `PersonEnrollment` pasa a `error`; no se emite un certificado sin QR. |
| **Trazabilidad** | UC-05, US-04, INV-06, INV-08 |
| **Tests** | `test_issuance_*`, `test_snapshot_*`, `test_render_determinism`, `test_qr_injection_required` |

---

### RF-10 — Generación de QR por certificado

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe generar un `VerificationToken` opaco por `Certificate` y una imagen QR que codifique la URL pública `/verify/{token}`, e inyectarla en el PDF final. |
| **Actor** | Sistema |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-10.1: token ≥32 bytes de entropía, único (INV-07).<br>RN-10.2: el token no contiene DNI ni datos identificables.<br>RN-10.3: el QR se inyecta según un `ImagePlacement`.<br>RN-10.4: el QR nunca contiene el DNI ni datos personales en la URL. |
| **Trazabilidad** | UC-05, US-04, INV-07 |
| **Tests** | `test_token_*`, `test_qr_generation_*`, `test_qr_injection_*`, `test_qr_url_has_no_pii` |

---

### RF-11 — Verificación pública por DNI

| Campo | Valor |
|---|---|
| **Descripción** | Cualquier persona puede consultar los certificados de un titular ingresando su DNI. La respuesta lista los certificados con tipo, fecha y estado, **sin exponer datos personales**. |
| **Actor** | Verificador anónimo |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-11.1: respuesta uniforme aunque el DNI no exista.<br>RN-11.2: no se expone `dni` ni `full_name` en la respuesta.<br>RN-11.3: rate limiting por IP y por DNI.<br>RN-11.4: validación estricta de formato de DNI antes de consultar la base.<br>RN-11.5: tiempo de respuesta constante entre DNI existente y no existente (anti-timing). |
| **Trazabilidad** | UC-08, US-05 |
| **Tests** | `test_verify_by_dni_*`, `test_verify_privacy_*`, `test_rate_limit_dni`, `test_verify_uniform_response`, `test_verify_constant_time` |

---

### RF-12 — Verificación pública por QR

| Campo | Valor |
|---|---|
| **Descripción** | Cualquier persona puede escanear el QR de un certificado y ver su estado (válido o revocado) sin exponer datos personales. |
| **Actor** | Verificador anónimo |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-12.1: token expirado → 410.<br>RN-12.2: token inválido → 404 con mensaje uniforme.<br>RN-12.3: incrementa `scan_count`.<br>RN-12.4: si el certificado está revocado, se muestra el motivo.<br>RN-12.5: 404 y 410 son indistinguibles en tiempo de respuesta. |
| **Trazabilidad** | UC-09, US-06, INV-07 |
| **Tests** | `test_verify_by_token_*`, `test_scan_count_*`, `test_token_error_constant_time` |

---

### RF-13 — Revocación de certificado

| Campo | Valor |
|---|---|
| **Descripción** | El Administrador puede revocar un certificado indicando un motivo. La revocación se refleja inmediatamente en la verificación pública. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-13.1: no se puede revocar dos veces.<br>RN-13.2: el QR sigue resolviendo, pero indica revocación.<br>RN-13.3: la revocación queda auditada con actor, motivo y timestamp. |
| **Trazabilidad** | UC-06, US-07 |
| **Tests** | `test_revocation_*` |

---

### RF-14 — Auditoría

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe registrar en `AuditLog` las acciones de emisión, verificación, revocación, publicación de plantilla y carga de Excel, con actor, timestamp y metadatos. |
| **Actor** | Sistema |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-14.1: `AuditLog` es inmutable (no UPDATE, no DELETE).<br>RN-14.2: registro obligatorio incluso si la operación falla.<br>RN-14.3: los `AuditLog` se retienen mínimo 5 años (trazabilidad legal).<br>RN-14.4: el `metadata` nunca incluye secretos, tokens ni contraseñas. |
| **Trazabilidad** | UC-07, US-08 |
| **Tests** | `test_audit_log_*`, `test_audit_immutable`, `test_audit_no_secrets_in_metadata` |

---

### RF-15 — Descarga de certificado

| Campo | Valor |
|---|---|
| **Descripción** | El Administrador y el Verificador (si el certificado lo permite) pueden descargar el PDF del certificado. |
| **Actor** | Administrador, Verificador anónimo |
| **Prioridad** | SHOULD |
| **Reglas de negocio** | RN-15.1: el PDF descargado tiene el mismo `pdf_sha256` que el emitido.<br>RN-15.2: certificados revocados pueden descargarse con marca de "revocado".<br>RN-15.3: la descarga pública solo es posible con token válido. |
| **Trazabilidad** | UC-05, UC-09, US-04, US-06 |
| **Tests** | `test_download_certificate_*` |

---

### RF-16 — Reintento de emisión fallida

| Campo | Valor |
|---|---|
| **Descripción** | El Administrador puede reintentar la emisión de `PersonEnrollment` en estado `error`, después de corregir los datos. |
| **Actor** | Administrador |
| **Prioridad** | SHOULD |
| **Reglas de negocio** | RN-16.1: el reintento solo aplica a `PersonEnrollment` en `error`.<br>RN-16.2: al reintentar, vuelve a `pending` y se procesa de nuevo. |
| **Trazabilidad** | UC-05, US-04 |
| **Tests** | `test_retry_failed_issuance_*` |

---

### RF-17 — Consulta de auditoría con filtros

| Campo | Valor |
|---|---|
| **Descripción** | El Administrador puede listar `AuditLog` filtrando por acción, tipo de entidad y rango de fechas. |
| **Actor** | Administrador |
| **Prioridad** | SHOULD |
| **Trazabilidad** | UC-07, US-08 |
| **Tests** | `test_audit_log_filter_*` |

---

### RF-18 — Previsualización de plantilla con datos de prueba

| Campo | Valor |
|---|---|
| **Descripción** | Antes de publicar, el Administrador puede generar un PDF de preview con datos ficticios para validar el diseño. |
| **Actor** | Administrador |
| **Prioridad** | COULD |
| **Trazabilidad** | UC-03, US-02 |
| **Tests** | `test_template_preview_*` |

---

### RF-19 — Autenticación de administrador

| Campo | Valor |
|---|---|
| **Descripción** | El sistema autentica al Administrador mediante JWT con rotación de refresh, blacklist de tokens, política de expiración corta y almacenamiento seguro. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-19.1: `access` expira en ≤ 15 min.<br>RN-19.2: `refresh` expira en ≤ 7 días.<br>RN-19.3: rotación obligatoria de refresh en cada uso (RTR).<br>RN-19.4: reuso de un refresh ya usado → invalidar toda la cadena del usuario y forzar re-login.<br>RN-19.5: cambio de password → invalidar todos los refresh del usuario.<br>RN-19.6: logout explícito → blacklist del access + refresh actuales.<br>RN-19.7: tokens transmitidos solo por HTTPS (TLS 1.2+).<br>RN-19.8: tokens en cookie `httpOnly` + `Secure` + `SameSite=Strict`; nunca en localStorage/sessionStorage.<br>RN-19.9: el header `Authorization` nunca se loguea ni aparece en errores.<br>RN-19.10: algoritmo de firma HS256 con secreto ≥ 256 bits, o RS256 con rotación de claves y `kid`. |
| **Controles ISO 27001** | A.5.15, A.5.17, A.8.5 |
| **Trazabilidad** | RF-19, RNF-05, RNF-07, RNF-20, RNF-21, RNF-22, RNF-23, RNF-28, RNF-29, RNF-30 |
| **Tests** | `test_access_token_expires_in_15min`, `test_refresh_rotation_on_use`, `test_refresh_reuse_invalidates_chain`, `test_password_change_invalidates_refresh`, `test_logout_blacklists_tokens`, `test_tokens_in_httponly_cookie`, `test_authorization_header_not_logged` |

---

### RF-20 — Protección de endpoints públicos

| Campo | Valor |
|---|---|
| **Descripción** | Los endpoints públicos de verificación no requieren autenticación, pero aplican defensa en profundidad: rate limiting, anti-enumeración, respuesta uniforme, y auditoría. |
| **Actor** | Sistema |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-20.1: `/public/*` no requiere JWT.<br>RN-20.2: rate limiting por IP (default 60 req/min).<br>RN-20.3: `/public/verify?dni=` aplica además rate limit por DNI (default 10 req/min por DNI).<br>RN-20.4: respuesta uniforme entre DNI existente sin certificados y DNI inexistente.<br>RN-20.5: respuesta respeta lista blanca de campos; nunca `dni`, `full_name`, `email`, `row_data`, `data_snapshot`.<br>RN-20.6: tras 5 intentos fallidos desde la misma IP en 1 min, se exige captcha o se bloquea temporalmente.<br>RN-20.7: cada request público queda en `AuditLog` con IP, timestamp, endpoint y resultado.<br>RN-20.8: CORS solo desde el dominio oficial del frontend.<br>RN-20.9: endpoints públicos son idempotentes y solo aceptan GET.<br>RN-20.10: alertas automáticas si el volumen público/hora supera 5× el promedio de las últimas 24h. |
| **Controles ISO 27001** | A.8.16, A.8.20, A.5.7 |
| **Trazabilidad** | RF-20, RNF-06, RNF-08, RNF-24, RNF-25, RNF-26 |
| **Tests** | `test_public_endpoint_rate_limit_by_ip`, `test_public_endpoint_rate_limit_by_dni`, `test_verify_response_uniform`, `test_verify_response_whitelist_fields`, `test_public_endpoint_audited`, `test_cors_restricted` |

---

### RF-21 — Anti-enumeración

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe evitar la enumeración de entidades sensibles (personas, certificados, tokens). |
| **Actor** | Sistema |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-21.1: IDs expuestos son UUID v7 (time-ordered, no secuenciales en claro); el timestamp de alta resolución queda expuesto, riesgo bajo (RNF-38, ADR-018).<br>RN-21.2: tokens QR ≥ 256 bits de entropía.<br>RN-21.3: errores 404 de token y de DNI son indistinguibles en tiempo de respuesta.<br>RN-21.4: rate limiting con backoff exponencial por IP tras N intentos. |
| **Controles ISO 27001** | A.8.11, A.8.12 |
| **Trazabilidad** | RF-11, RF-12, RNF-24 |
| **Tests** | `test_uuid_not_sequential`, `test_404_response_time_constant`, `test_backoff_exponential` |

---

### RF-22 — Envío de certificados por email

| Campo | Valor |
|---|---|
| **Descripción** | El Administrador envía por email los certificados **emitidos** de una promoción a sus participantes, usando la configuración SMTP del sistema. El correo contiene un **enlace de verificación/descarga** con token; **no adjunta el PDF**. |
| **Actor** | Administrador |
| **Prioridad** | SHOULD |
| **Entradas** | `enrollment_id`, filtro opcional (`only_pending`, `certificate_ids`, `force`), configuración SMTP activa |
| **Salidas** | `BatchResult` (`sent`, `skipped`, `errors`, `error_details[]`) + registros `EmailLog` |
| **Reglas de negocio** | RN-22.1: solo certificados `issued` (nunca `revoked`).<br>RN-22.2: destinatario = email del participante; sin email → `skipped: missing_email`.<br>RN-22.3: idempotente por `(certificate_id, email)`; no reenvía salvo `force=true`.<br>RN-22.4: errores por destinatario aislados; no abortan el lote.<br>RN-22.5: el email incluye enlace de verificación/descarga con token; **no** adjunta PDF (ISO A.5.34).<br>RN-22.6: requiere configuración SMTP válida; si no → 409 `email_not_configured`.<br>RN-22.7: respeta el rate limit de envío (RNF-39).<br>RN-22.8: la credencial SMTP nunca se expone al cliente (RNF-40).<br>RN-22.9: cada intento → `EmailLog` + `AuditLog` (RNF-41, INV-10).<br>RN-22.10: lotes grandes → Celery (fase 2); pequeños → síncrono con timeout. |
| **Controles ISO 27001** | A.5.14, A.5.34, A.8.24 |
| **Trazabilidad** | UC-02, US-10, INV-10, ADR-020, ADR-021, RNF-39, RNF-40, RNF-41 |
| **Tests** | `test_send_emails_to_enrollment_participants`, `test_send_emails_skips_missing_email`, `test_send_emails_idempotent`, `test_send_emails_not_configured`, `test_email_log_recorded`, `test_email_rate_limit` |

---

### RF-23 — Home pública con buscador

| Campo | Valor |
|---|---|
| **Descripción** | `/` es la home pública con un buscador por DNI que consulta `/public/verify`; `/verify/{token}` mantiene la verificación por QR. El acceso administrativo se ofrece desde el footer del layout público. |
| **Actor** | Verificador anónimo |
| **Prioridad** | SHOULD |
| **Reglas de negocio** | RN-23.1: `/` no requiere autenticación.<br>RN-23.2: el buscador usa `/public/verify?dni=` y hereda rate limiting y anti-enumeración (RF-20, RNF-24).<br>RN-23.3: `/verify` redirige (301) a `/`.<br>RN-23.4: `/verify/{token}` permanece para el QR (US-06).<br>RN-23.5: el footer con enlace "Acceso administrativo" solo se muestra en el layout público, nunca en `/admin`.<br>RN-23.6: enlace accesible (texto claro, foco visible, contraste AA). |
| **Controles ISO 27001** | A.8.16 |
| **Trazabilidad** | UC-08, US-05, US-06, RNF-12, RNF-24 |
| **Tests** | `test_home_public_render`, `test_verify_redirects_to_home`, e2e `home.spec.ts` |

---

### Resumen de RF

| Prioridad | Cantidad | IDs |
|---|---|---|
| MUST | 16 | RF-01..RF-14, RF-19..RF-21 |
| SHOULD | 5 | RF-15, RF-16, RF-17, RF-22, RF-23 |
| COULD | 1 | RF-18 |
| WON'T (v1) | — | — |

---

## Parte C — Requisitos No Funcionales

### RNF-01 — Performance en emisión

| Campo | Valor |
|---|---|
| **Categoría ISO 25010** | Performance Efficiency — Time Behaviour |
| **Métrica** | Emitir 1.000 certificados en < 10 min (≈ 0.6 s/certificado). |
| **Verificación** | Test de carga con `locust` o `k6` sobre lote sintético de 1.000 filas. |
| **Trazabilidad** | OBJ-03, RF-09 |
| **Prioridad** | MUST |

### RNF-02 — Performance en verificación

| Campo | Valor |
|---|---|
| **Categoría** | Performance Efficiency — Time Behaviour |
| **Métrica** | Verificación por DNI o token responde en < 500 ms (p95). |
| **Verificación** | Benchmark con datos de 50.000 certificados. |
| **Trazabilidad** | OBJ-02, RF-11, RF-12 |
| **Prioridad** | MUST |

### RNF-03 — Determinismo de render

| Campo | Valor |
|---|---|
| **Categoría** | Functional Correctness — Determinism |
| **Métrica** | Mismo `(template_version, data_snapshot)` ⇒ mismo `pdf_sha256`, 100% de las veces. |
| **Verificación** | Test de propiedad con `hypothesis`: re-renderizar 100 veces; todos los hashes coinciden. |
| **Trazabilidad** | OBJ-01, RF-09, INV-08 |
| **Prioridad** | MUST |

### RNF-04 — Disponibilidad

| Campo | Valor |
|---|---|
| **Categoría** | Reliability — Availability |
| **Métrica** | 99.5% mensual para endpoints públicos de verificación. |
| **Verificación** | Monitoreo con uptime checks externos + alertas. |
| **Trazabilidad** | OBJ-02 |
| **Prioridad** | SHOULD |

### RNF-05 — Seguridad de tokens

| Campo | Valor |
|---|---|
| **Categoría** | Security — Confidentiality |
| **Métrica** | Token QR ≥ 256 bits de entropía, generado con CSPRNG. |
| **Verificación** | Test `test_token_has_minimum_entropy` + revisión de código. |
| **Trazabilidad** | OBJ-01, INV-07, RF-10 |
| **Prioridad** | MUST |

### RNF-06 — Privacidad en endpoints públicos

| Campo | Valor |
|---|---|
| **Categoría** | Security — Privacy |
| **Métrica** | Ningún endpoint público retorna `dni`, `full_name`, `email`, `row_data` ni `data_snapshot`. |
| **Verificación** | Test de contrato: introspección de respuesta contra lista blanca. |
| **Trazabilidad** | OBJ-06, RF-11, RF-12 |
| **Prioridad** | MUST |

### RNF-07 — Autenticación obligatoria en endpoints admin

| Campo | Valor |
|---|---|
| **Categoría** | Security — Authenticity |
| **Métrica** | Todos los endpoints `/api/v1/*` (excepto `/public/*` y `/auth/*`) requieren JWT válido; respuesta 401 si no. |
| **Verificación** | Test paramétrico sobre todos los endpoints. |
| **Trazabilidad** | RF-19 |
| **Prioridad** | MUST |

### RNF-08 — Rate limiting

| Campo | Valor |
|---|---|
| **Categoría** | Security — Resistance |
| **Métrica** | 60 req/min por IP en endpoints públicos; 429 con header `Retry-After`. |
| **Verificación** | Test de carga que verifica bloqueo en el request 61. |
| **Trazabilidad** | RF-20 |
| **Prioridad** | MUST |

### RNF-09 — Trazabilidad (auditoría)

| Campo | Valor |
|---|---|
| **Categoría** | Security — Accountability |
| **Métrica** | 100% de emisiones, revocaciones, publicaciones y verificaciones quedan en `AuditLog` con actor, timestamp y metadatos. |
| **Verificación** | Test de integración: cada operación sensible genera exactamente una fila. |
| **Trazabilidad** | OBJ-04, RF-14 |
| **Prioridad** | MUST |

### RNF-10 — Integridad de datos

| Campo | Valor |
|---|---|
| **Categoría** | Security — Integrity |
| **Métrica** | Ninguna operación puede crear redundancia ni inconsistencia; constraints y triggers activos. |
| **Verificación** | Suite de tests de invariantes (INV-01..INV-09). |
| **Trazabilidad** | OBJ-01 |
| **Prioridad** | MUST |

### RNF-11 — Usabilidad del editor

| Campo | Valor |
|---|---|
| **Categoría** | Usability — Operability |
| **Métrica** | Administrador sin capacitación previa diseña y publica plantilla en < 15 min. |
| **Verificación** | Test con 3 usuarios reales midiendo tiempo y errores. |
| **Trazabilidad** | OBJ-05, RF-06, RF-07, RF-08 |
| **Prioridad** | SHOULD |

### RNF-12 — Accesibilidad de páginas públicas

| Campo | Valor |
|---|---|
| **Categoría** | Usability — Accessibility |
| **Métrica** | Páginas de verificación cumplen WCAG 2.2 AA. |
| **Verificación** | `axe-core` en CI + auditoría manual. |
| **Trazabilidad** | OBJ-02 |
| **Prioridad** | SHOULD |

### RNF-13 — Mantenibilidad del código

| Campo | Valor |
|---|---|
| **Categoría** | Maintainability — Modularity |
| **Métrica** | Cobertura ≥ 85% en el **backend** (`apps/`); cero violaciones de `import-linter`; complejidad ciclomática promedio < 8. (La cobertura del frontend se cubre en RNF-43.) |
| **Verificación** | `pytest --cov`, `import-linter`, `radon` en CI. |
| **Trazabilidad** | OBJ-06 |
| **Prioridad** | MUST |

### RNF-14 — Portabilidad de storage

| Campo | Valor |
|---|---|
| **Categoría** | Portability — Adaptability |
| **Métrica** | Cambiar de filesystem a S3 requiere solo modificar `STORAGE_BACKEND`; cero cambios de código. |
| **Verificación** | Suite corre contra `LocalFilesystemStorage` y `S3Storage` (MinIO en CI). |
| **Trazabilidad** | ADR-007 |
| **Prioridad** | MUST |

### RNF-15 — Escalabilidad horizontal del worker

| Campo | Valor |
|---|---|
| **Categoría** | Scalability |
| **Métrica** | Añadir workers Celery escala throughput linealmente hasta 4 workers. |
| **Verificación** | Benchmark en 1, 2, 4 workers procesando 5.000 certificados. |
| **Trazabilidad** | OBJ-03, RF-09 |
| **Prioridad** | SHOULD |

### RNF-16 — Compatibilidad de navegadores

| Campo | Valor |
|---|---|
| **Categoría** | Compatibility |
| **Métrica** | Editor y páginas públicas funcionan en Chrome, Edge, Firefox, Safari (últimas 2 versiones). |
| **Verificación** | Playwright multi-browser en CI. |
| **Trazabilidad** | RF-06, RF-11, RF-12 |
| **Prioridad** | SHOULD |

### RNF-17 — Idioma de la interfaz

| Campo | Valor |
|---|---|
| **Categoría** | Usability — Localization |
| **Métrica** | 100% de textos de UI en español latinoamericano; fechas en `dd/MM/yyyy` o `d 'de' MMMM 'de' yyyy`. |
| **Verificación** | Revisión de catálogos i18n; test que verifica que no haya strings hardcodeados. |
| **Trazabilidad** | ADR-001 |
| **Prioridad** | MUST |

### RNF-18 — Tiempo de arranque del sistema

| Campo | Valor |
|---|---|
| **Categoría** | Performance Efficiency — Resource Utilization |
| **Métrica** | Stack completo (docker compose) levanta en < 60s en desarrollo. |
| **Verificación** | Test en CI que mide `docker compose up` hasta healthcheck OK. |
| **Trazabilidad** | RNF-13 |
| **Prioridad** | COULD |

### RNF-19 — Respaldo y recuperación

| Campo | Valor |
|---|---|
| **Categoría** | Reliability — Recoverability |
| **Métrica** | RPO ≤ 24h; RTO ≤ 4h para base de datos y PDFs. |
| **Verificación** | Simulacro mensual de restauración desde backup. |
| **Trazabilidad** | OBJ-06 |
| **Prioridad** | MUST |

### RNF-20 — Preparación ISO 27001

| Campo | Valor |
|---|---|
| **Categoría** | Security — Compliance |
| **Métrica** | Diseño cumple controles A.5, A.8, A.9, A.12 del Anexo A de ISO 27001:2022. |
| **Verificación** | Auditoría interna contra checklist; documentación en `docs/compliance/`. |
| **Trazabilidad** | OBJ-06, RNF-05..RNF-10 |
| **Prioridad** | MUST |

### RNF-21 — Rotación de refresh tokens

| Campo | Valor |
|---|---|
| **Categoría** | Security — Authenticity |
| **Métrica** | 100% de los usos de refresh generan nuevo refresh e invalidan el anterior. |
| **Verificación** | Test: usar refresh → nuevo refresh → usar el viejo → 401. |
| **Controles ISO 27001** | A.5.17, A.8.5 |
| **Trazabilidad** | RF-19, RN-19.3 |
| **Prioridad** | MUST |

### RNF-22 — Detección de reuso de tokens

| Campo | Valor |
|---|---|
| **Categoría** | Security — Resistance |
| **Métrica** | Reuso de refresh ya usado → invalidar cadena completa + AuditLog + alerta. |
| **Verificación** | Test que fuerza reuso y verifica invalidación total. |
| **Controles ISO 27001** | A.5.7, A.8.16 |
| **Trazabilidad** | RF-19, RN-19.4 |
| **Prioridad** | MUST |

### RNF-23 — Almacenamiento seguro de tokens en cliente

| Campo | Valor |
|---|---|
| **Categoría** | Security — Confidentiality |
| **Métrica** | Tokens en cookie `httpOnly` + `Secure` + `SameSite=Strict`. Cero uso de `localStorage`/`sessionStorage`. |
| **Verificación** | Test E2E con Playwright que inspecciona cookies y storage. |
| **Controles ISO 27001** | A.8.5, A.8.24 |
| **Trazabilidad** | RF-19, RN-19.8, ADR-009 |
| **Prioridad** | MUST |

### RNF-24 — Respuesta uniforme (anti-enumeración)

| Campo | Valor |
|---|---|
| **Categoría** | Security — Privacy |
| **Métrica** | DNI inexistente y DNI sin certificados devuelven payload y status idénticos; desviación de tiempo < 50 ms. |
| **Verificación** | Test de integración + benchmark de tiempos. |
| **Controles ISO 27001** | A.8.11, A.8.12 |
| **Trazabilidad** | RF-11, RF-12, RF-21, RN-21.3 |
| **Prioridad** | MUST |

### RNF-25 — Auditoría de accesos públicos

| Campo | Valor |
|---|---|
| **Categoría** | Security — Accountability |
| **Métrica** | 100% de requests a `/public/*` quedan en `AuditLog` con IP, timestamp, endpoint, resultado. |
| **Verificación** | Test que dispara requests y verifica filas. |
| **Controles ISO 27001** | A.8.15, A.8.16 |
| **Trazabilidad** | RF-14, RF-20, RN-20.7 |
| **Prioridad** | MUST |

### RNF-26 — Alertas de anomalías

| Campo | Valor |
|---|---|
| **Categoría** | Security — Monitoring |
| **Métrica** | Alerta automática si requests públicos/hora > 5× promedio 24h. |
| **Verificación** | Test de regla de alerta con datos sintéticos. |
| **Controles ISO 27001** | A.8.16 |
| **Trazabilidad** | RF-20, RN-20.10 |
| **Prioridad** | SHOULD |

### RNF-27 — TLS obligatorio

| Campo | Valor |
|---|---|
| **Categoría** | Security — Cryptography |
| **Métrica** | TLS 1.2+ obligatorio; HTTP → HTTPS (301); HSTS ≥ 6 meses. |
| **Verificación** | SSL Labs grade A o superior; `testssl.sh` en CI/CD. |
| **Controles ISO 27001** | A.8.24, A.8.20 |
| **Trazabilidad** | RF-19, RN-19.7 |
| **Prioridad** | MUST |

### RNF-28 — Gestión de secretos

| Campo | Valor |
|---|---|
| **Categoría** | Security — Key Management |
| **Métrica** | Ningún secreto (`SECRET_KEY`, credenciales DB, claves JWT) en el repo. Todo inyectado desde vault/secret manager o env vars. |
| **Verificación** | `gitleaks`/`trufflehog` en CI; `.env` en `.gitignore`. |
| **Controles ISO 27001** | A.8.24, A.5.17 |
| **Trazabilidad** | RF-19, ADR-010 |
| **Prioridad** | MUST |

### RNF-29 — Rotación de claves JWT

| Campo | Valor |
|---|---|
| **Categoría** | Security — Key Management |
| **Métrica** | Clave de firma JWT rota cada ≤ 90 días sin invalidar sesiones activas (kid). |
| **Verificación** | Documentación del proceso + test de compatibilidad con múltiples `kid`. |
| **Controles ISO 27001** | A.8.24 |
| **Trazabilidad** | RF-19, RN-19.10, ADR-010 |
| **Prioridad** | SHOULD |

### RNF-30 — Bloqueo por intentos fallidos

| Campo | Valor |
|---|---|
| **Categoría** | Security — Resistance |
| **Métrica** | Tras 5 intentos de login fallidos desde misma IP/usuario en 15 min, bloqueo temporal de 15 min. |
| **Verificación** | Test de integración que dispara intentos y verifica bloqueo. |
| **Controles ISO 27001** | A.8.5 |
| **Trazabilidad** | RF-19, RN-19.1 |
| **Prioridad** | MUST |

### RNF-31 — Validación de PDFs subidos

| Campo | Valor |
|---|---|
| **Categoría** | Security — Input Validation |
| **Métrica** | 100% de PDFs subidos pasan validación de magic bytes (`%PDF-`) y no contienen JavaScript embebido ni acciones automáticas. |
| **Verificación** | Test con PDFs maliciosos de prueba (JS embebido, `/OpenAction`, `/AA`). |
| **Controles ISO 27001** | A.8.28 (desarrollo seguro) |
| **Trazabilidad** | RF-06, RN-06.4, RN-06.5 |
| **Prioridad** | MUST |

### RNF-32 — Validación de imágenes subidas

| Campo | Valor |
|---|---|
| **Categoría** | Security — Input Validation |
| **Métrica** | 100% de imágenes pasan validación de magic bytes y re-encodeo (evita polyglot files). |
| **Verificación** | Test con imágenes maliciosas (SVG con JS, PNG con payload). |
| **Controles ISO 27001** | A.8.28 |
| **Trazabilidad** | RF-06 |
| **Prioridad** | MUST |

### RNF-33 — Sanitización de contenido Excel

| Campo | Valor |
|---|---|
| **Categoría** | Security — Input Validation |
| **Métrica** | El contenido del Excel nunca se ejecuta; solo se parsea con `openpyxl` en modo `read_only` + `data_only`. Fórmulas se ignoran. |
| **Verificación** | Test con Excel que contiene fórmulas y macros. |
| **Controles ISO 27001** | A.8.28 |
| **Trazabilidad** | RF-04, RN-04.5 |
| **Prioridad** | MUST |

### RNF-34 — Prevención de path traversal

| Campo | Valor |
|---|---|
| **Categoría** | Security — Input Validation |
| **Métrica** | Nombres de archivo subidos se normalizan; no se usan para construir rutas; storage usa UUIDs internos. |
| **Verificación** | Test con nombres maliciosos (`../../etc/passwd`, `..%2F..%2Fetc%2Fpasswd`). |
| **Controles ISO 27001** | A.8.28 |
| **Trazabilidad** | RF-04, RF-06 |
| **Prioridad** | MUST |

### RNF-35 — Headers de seguridad HTTP

| Campo | Valor |
|---|---|
| **Categoría** | Security — Web |
| **Métrica** | Todas las respuestas incluyen: `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Content-Security-Policy` estricta, `Referrer-Policy: no-referrer`. |
| **Verificación** | Test de headers en cada respuesta. |
| **Controles ISO 27001** | A.8.20, A.8.24 |
| **Trazabilidad** | RF-19, RF-20 |
| **Prioridad** | MUST |

### RNF-36 — Cifrado de PDFs sensibles

| Campo | Valor |
|---|---|
| **Categoría** | Security — Cryptography |
| **Métrica** | PDFs emitidos se almacenan con cifrado en reposo (S3 SSE o equivalente). |
| **Verificación** | Configuración de storage + test de que el archivo en disco está cifrado. |
| **Controles ISO 27001** | A.8.24 |
| **Trazabilidad** | RF-09, RF-15 |
| **Prioridad** | SHOULD |

### RNF-37 — Retención de datos

| Campo | Valor |
|---|---|
| **Categoría** | Compliance — Data Retention |
| **Métrica** | Certificados y auditoría ≥ 5 años; Excel de origen eliminado tras 30 días; PDFs de drafts eliminados tras 90 días. |
| **Verificación** | Job de limpieza con test de retención. |
| **Controles ISO 27001** | A.5.33 (protección de registros), A.8.10 (eliminación de información) |
| **Trazabilidad** | RF-04, RF-14 |
| **Prioridad** | MUST |

---

### RNF-38 — UUID v7 para nuevas entidades

| Campo | Valor |
|---|---|
| **Categoría** | Performance Efficiency — Resource Utilization |
| **Métrica** | 100% de entidades nuevas usan UUID v7 (time-ordered); el orden lexicográfico sigue al orden temporal (mejor localidad de índice). El timestamp de alta resolución queda expuesto; riesgo bajo. |
| **Verificación** | `test_uuid_v7_generated` (versión == 7) + revisión de `UUIDModel`. |
| **Trazabilidad** | RF-21, ADR-018 |
| **Prioridad** | SHOULD |

### RNF-39 — Rate limiting de envíos por email

| Campo | Valor |
|---|---|
| **Categoría** | Security — Resistance |
| **Métrica** | ≤ 30 envíos/min y ≤ 500/día (límite de Gmail personal) configurables; excedente → 429 con `Retry-After`. |
| **Verificación** | Test que supera el límite y verifica 429. |
| **Controles ISO 27001** | A.8.6, A.8.16 |
| **Trazabilidad** | RF-22, ADR-020 |
| **Prioridad** | MUST |

### RNF-40 — Cifrado de credenciales SMTP

| Campo | Valor |
|---|---|
| **Categoría** | Security — Cryptography |
| **Métrica** | La contraseña SMTP se almacena cifrada con **Fernet** (AES-128-CBC + HMAC-SHA256, clave maestra de 32 bytes); nunca en claro, ni en logs, ni en respuestas de API. |
| **Verificación** | Test que verifica que la fila no contiene el plaintext y que el descifrado funciona. |
| **Controles ISO 27001** | A.8.24, A.5.17 |
| **Trazabilidad** | RF-22, ADR-021 |
| **Prioridad** | MUST |

### RNF-41 — Registro de envíos

| Campo | Valor |
|---|---|
| **Categoría** | Security — Accountability |
| **Métrica** | 100% de los intentos de envío quedan en `EmailLog` (certificate_id, destinatario, estado, error, timestamp) + `AuditLog`; retención ≥ 5 años. |
| **Verificación** | Test que envía y verifica las filas y su inmutabilidad. |
| **Controles ISO 27001** | A.8.15, A.8.16 |
| **Trazabilidad** | RF-22, INV-10 |
| **Prioridad** | MUST |

### RNF-42 — Visualización de PDF en modal (UX)

| Campo | Valor |
|---|---|
| **Categoría** | Usability — Operability |
| **Métrica** | Los PDFs (versión de plantilla y certificado) se visualizan en un modal con zoom, navegación de páginas, descarga y cierre con `Esc`; sin abrir pestañas nuevas. |
| **Verificación** | Test E2E del `PdfViewerDialog`. |
| **Trazabilidad** | US-02, RF-18, RNF-16 |
| **Prioridad** | COULD |

### RNF-43 — Cobertura de tests del frontend

| Campo | Valor |
|---|---|
| **Categoría** | Maintainability — Testability |
| **Métrica** | Cobertura de líneas ≥ 75% en los módulos de lógica y componentes del frontend (`frontend/lib/**`, `frontend/components/**`). |
| **Verificación** | `vitest run --coverage` con umbral configurado (T-122). |
| **Trazabilidad** | RNF-13 |
| **Prioridad** | SHOULD |

---

### Resumen de RNF

| Categoría ISO 25010 | RNFs |
|---|---|
| Performance Efficiency | RNF-01, RNF-02, RNF-18, RNF-38 |
| Reliability | RNF-04, RNF-19 |
| Security | RNF-05..RNF-10, RNF-20..RNF-37, RNF-39..RNF-41 |
| Usability | RNF-11, RNF-12, RNF-17, RNF-42 |
| Maintainability | RNF-13, RNF-43 |
| Portability | RNF-14 |
| Scalability | RNF-15 |
| Compatibility | RNF-16 |
| Functional Correctness | RNF-03 |

**Prioridad**:
- MUST: 30
- SHOULD: 8
- COULD: 2

---

## Parte D — Matriz de trazabilidad completa

| OBJ | RF | RNF | UC | US | INV | Tests |
|---|---|---|---|---|---|---|
| OBJ-01 | RF-09, RF-10, RF-13, RF-21 | RNF-03, RNF-05, RNF-10, RNF-24 | UC-05, UC-06 | US-04, US-07 | INV-06, INV-07, INV-08 | `test_issuance_*`, `test_token_*`, `test_render_determinism` |
| OBJ-02 | RF-11, RF-12, RF-15, RF-20, RF-23 | RNF-02, RNF-04, RNF-12, RNF-24, RNF-25 | UC-08, UC-09 | US-05, US-06 | — | `test_verify_by_dni_*`, `test_verify_by_token_*`, `test_rate_limit_*` |
| OBJ-03 | RF-09 | RNF-01, RNF-15 | UC-05 | US-04 | — | `test_issuance_load_*` |
| OBJ-04 | RF-14, RF-17 | RNF-09, RNF-25 | UC-07 | US-08 | — | `test_audit_log_*` |
| OBJ-05 | RF-04, RF-06, RF-07, RF-08, RF-22 | RNF-11, RNF-18, RNF-33, RNF-34, RNF-42 | UC-02, UC-03, UC-04 | US-01, US-02, US-03 | INV-01, INV-03, INV-09 | `test_excel_ingestion_*`, `test_template_*` |
| OBJ-06 | RF-19, RF-20 | RNF-06, RNF-07, RNF-08, RNF-19, RNF-20, RNF-21..RNF-43 | UC-01..UC-07 | — | — | `test_auth_*`, `test_security_*`, `test_privacy_*` |

**Regla de completitud**: ninguna fila puede tener RF sin test, ni test sin RF. Verificado por `scripts/verify_traceability.py` en CI.

---

## Parte E — Requisitos descartados (WON'T) y su justificación

| ID | Requisito | Motivo de descarte |
|---|---|---|
| WON'T-01 | Multi-tenant | Single-tenant confirmado. |
| WON'T-02 | Roles múltiples | Solo Administrador. |
| WON'T-03 | Firma digital PAdES | Firma visual por ahora. |
| WON'T-04 | Firma por persona | Firma institucional única. |
| WON'T-05 | ~~Envío por email~~ | **Retirado**: ahora es RF-22 (Iteración 9, post-F7). |
| WON'T-06 | API pública para integraciones | Solo verificación. |
| WON'T-07 | Dashboards analíticos | Fase 2. |
| WON'T-08 | Traducción a otros idiomas | Solo español latinoamericano. |
| WON'T-09 | App móvil nativa | Solo web responsive. |
| WON'T-10 | Validación de DNI contra RENIEC/SUNAT | Solo formato. |
| WON'T-11 | OAuth2 / SSO | Fuera de alcance v1. |
| WON'T-12 | WebAuthn / 2FA | Fase 2. |