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
| **Reglas de negocio** | RN-02.1: `(certificate_type_id, key)` único.<br>RN-02.2: `source` ∈ {person, enrollment, system, literal}.<br>RN-02.3: `data_type` ∈ {text, number, date, bool}.<br>RN-02.4: la UI del tipo permite listar y crear `FieldDefinition` (incluido un atajo "campos base": DNI, Nombre, Email).<br>RN-02.5: el Administrador puede **editar** (`PATCH /certificate-types/{id}/fields/{field_id}`) y **eliminar** un `FieldDefinition`; la eliminación se bloquea si el campo está usado en algún `FieldPlacement` (`field_has_placements` → 409). |
| **Trazabilidad** | UC-01, US-09 |
| **Tests** | `test_field_definition_create`, `test_field_definition_unique_key`, `test_field_definition_source_enum`, `FieldsManager.test.tsx` |

---

### RF-03 — Creación de promociones (Enrollment)

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe permitir crear una `Enrollment` (promoción) asociada a un `CertificateType`, con nombre y fecha de emisión. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-03.1: una `Enrollment` nace en estado `draft`.<br>RN-03.2: `issue_date` puede ser nula (se fija al emitir).<br>RN-03.3: la UI de alta (`/admin/enrollments/new`) exige `name` y `certificate_type_id` válidos (zod) y redirige al detalle.<br>RN-03.4: el detalle permite "Agregar asistente" en un modal y "Descargar plantilla" (formato de carga XLSX).<br>RN-03.5: el detalle de la promoción lista los participantes con **nombre y DNI** (no identificadores técnicos); si la persona no está resuelta, muestra "Sin identificar". `row_data` no se expone.<br>RN-03.6: los datos del titular (nombre/DNI/email) son corregibles desde el detalle de la promoción (`PATCH /persons/{id}`); afecta a emisiones futuras, no a los certificados ya emitidos (snapshot congelado).<br>RN-03.8: el detalle permite **buscar participantes por DNI** (coincidencia parcial, filtrada en el servidor: `GET /enrollments/{id}/person-enrollments?dni=`) para corregir sus datos.<br>RN-03.9: el nombre de la persona se guarda en Unicode **NFC**, de modo que las tildes pegadas como carácter combinante no queden separadas.<br>RN-03.7: la promoción es editable (`PATCH /enrollments/{id}`): el **nombre** siempre; la **fecha de emisión** solo antes de emitir (`draft`/`ready`); si ya se emitió → `enrollment_locked` (409). |
| **Trazabilidad** | UC-02, US-01 |
| **Tests** | `test_enrollment_create`, `test_enrollment_initial_status_draft`, `NewEnrollmentPage`, `AddParticipantDialog` |

---

### RF-04 — Carga de participantes desde Excel

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe procesar un archivo `.xlsx`, mapear sus columnas a `FieldDefinition`, resolver `Person` por DNI (upsert) y crear `PersonEnrollment` en estado `pending`, `error` o `skipped`. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Entradas** | Archivo `.xlsx`, mapeo columna→key |
| **Salidas** | `EnrollmentBatch` + `PersonEnrollment` |
| **Reglas de negocio** | RN-04.1: idempotente por SHA-256 del archivo.<br>RN-04.2: `Person` única por DNI (INV-05).<br>RN-04.3: `PersonEnrollment` único por `(enrollment, person)` (INV-04).<br>RN-04.4: una fila con error no aborta el lote.<br>RN-04.5: el archivo subido nunca se ejecuta; solo se parsea con openpyxl (previene macros).<br>RN-04.6: el archivo se almacena con nombre aleatorio (no el original) y se elimina tras N días.<br>RN-04.7: el sistema ofrece una plantilla `.xlsx` descargable con una columna por `FieldDefinition` (encabezados = `label`); si el tipo **no tiene campos**, la descarga responde 409 `certificate_type_has_no_fields` y la UI guía a definirlos.<br>RN-04.8: alta unitaria de participante (`POST /enrollments/{id}/participants`): valida DNI (formato), campos obligatorios, no duplicado y `Enrollment` no en `issuing`/`archived` (draft, ready o issued); crea `PersonEnrollment` en `pending`.<br>RN-04.9: los errores de ingesta se pueden descargar como CSV (`errors_csv_url`).<br>RN-04.10: si el tipo de certificado no tiene `FieldDefinition`, el formulario de alta unitaria muestra un aviso con enlace para definirlos y no permite guardar.<br>RN-04.11: tanto el alta unitaria como la carga Excel permiten agregar participantes mientras el `Enrollment` no esté en `issuing` ni `archived` (draft, ready o issued). Los nuevos quedan `pending`; para emitirlos se vuelve a marcar la promoción como `ready` y se emite (se usa la versión **vigente** y **no** se alteran los certificados previos).<br>RN-04.12: los valores propios de la promoción de un participante (`row_data`) son corregibles (`PATCH /enrollments/{id}/person-enrollments/{pe_id}`) mientras no esté `issued`/`skipped`; si lo está → `participant_locked` (409).<br>RN-04.12: si la carga cambia el correo de una persona existente, la respuesta lo informa en `email_changes` (fila, DNI, nombre, correo anterior y nuevo; el mismo hecho auditado como `person_email_updated`) y la UI muestra un aviso visible con la lista. Reprocesar el mismo archivo no cambia nada y devuelve la lista vacía. |
| **Trazabilidad** | UC-02, US-01, INV-04, INV-05 |
| **Tests** | `test_excel_ingestion_*`, `test_person_resolver_*`, `test_participants.py`, `test_ingestion_errors_csv.py` |

---

### RF-05 — Marcado de promoción como lista

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe permitir al Administrador marcar una `Enrollment` como `ready`, validando que exista al menos una `TemplateVersion` publicada y al menos un `PersonEnrollment` en `pending`. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-05.1: guards obligatorios (template publicada + personas pendientes).<br>RN-05.2: si guards fallan → `DomainError`.<br>RN-05.3: la UI pide **confirmación** antes de marcar la promoción como lista. |
| **Trazabilidad** | UC-02, US-01 |
| **Tests** | `test_enrollment_mark_ready_*` |

---

### RF-06 — Diseño de plantilla

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe permitir crear `Template` y `TemplateVersion` en estado `draft`, asociando un PDF y posicionando `FieldPlacement` e `ImagePlacement` con coordenadas relativas. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-06.1: ratios en [0,1] y no exceden canvas (INV-03).<br>RN-06.2: coherencia de `certificate_type_id` (INV-09).<br>RN-06.3: una `TemplateVersion` nueva se clona desde la última publicada si existe.<br>RN-06.4: solo se aceptan PDFs con magic bytes `%PDF-`; nunca otros formatos renombrados.<br>RN-06.5: PDFs subidos se validan para no contener JavaScript embebido ni acciones automáticas.<br>RN-06.6: los placements aceptan `rotation` (grados) con pivote en el vértice superior-izquierdo, idéntico en editor y render.<br>RN-06.7: los assets de imagen (firma/sello/logo) se validan por magic bytes (PNG/JPEG/GIF/WEBP) y se sirven por `GET /assets/{id}/content`.<br>RN-06.8: la paleta de campos lista todo `FieldDefinition` sin `FieldPlacement` en la versión; al eliminar un placement y guardar, el campo vuelve a estar disponible para colocarlo (INV-09).<br>RN-06.9: el editor presenta la hoja (PDF) sobre un área de trabajo de fondo contrastado, con sombra alrededor de la hoja (efecto de "papel flotante", estilo Canva) y centrada, para separarla visualmente del fondo.<br>RN-06.10: la plantilla es editable (`PATCH /templates/{id}`): nombre y estado activo.<br>RN-06.11 (T-241): cada objeto del panel "Objetos" tiene un botón "Eliminar" propio; no hace falta seleccionarlo antes en el lienzo. Se deshabilita en versiones publicadas. El borrado se persiste al guardar (sin guardar, puede deshacerse).<br>RN-06.12 (T-242): todo botón que solo muestra un ícono tiene un tooltip con su acción, visible al pasar el puntero y al recibir el foco del teclado (`role="tooltip"`), además de su `aria-label`.<br>RN-06.13 (T-243): el QR es un tipo de objeto propio del editor (`qr`), distinto de la imagen aunque se persista como `ImagePlacement` con un asset `kind=qr`. `ImagePlacementRead` expone `asset_kind`. Comportamiento propio: se dibuja como un QR simulado (no como "IMG"), es siempre cuadrado en puntos del PDF, no se duplica (uno por versión) y su panel de propiedades muestra el lado en cm y su posición. Tamaño mínimo recomendado: 2 cm de lado (aviso, no bloqueo).<br>RN-06.14: al guardar se persiste cualquier propiedad modificada de un placement (posición, tamaño, giro, orden, campo, imagen, formato y "solo si no está presellado"), aunque sea la única que cambió. |
| **Trazabilidad** | UC-03, US-02, INV-03, INV-09 |
| **Tests** | `test_template_version_*`, `test_field_placement_*`, `test_image_placement_*`, `test_pdf_magic_bytes`, `test_pdf_no_embedded_js`, `test_assets.py`, `tests/unit/components/admin/templates/editor/field-palette.test.tsx`, `tests/unit/components/admin/templates/editor/pdf-canvas.test.tsx` |

---

### RF-07 — Formato de párrafo configurable

| Campo | Valor |
|---|---|
| **Descripción** | Cada `FieldPlacement` debe tener un `ParagraphFormat` con alineación, valign, fuente, tamaño, color, line-height, overflow, uppercase, prefix, suffix y date_format. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-07.1: `overflow` ∈ {clip, shrink, wrap}.<br>RN-07.2: si `overflow=shrink`, el render reduce el font antes de desbordar.<br>RN-07.3: `font_family` solo de una lista blanca de fuentes empaquetadas (determinismo).<br>RN-07.4: soporte de texto enriquecido `bold`/`italic`/`underline` (variantes de fuente + subrayado).<br>RN-07.5: el editor previsualiza el `ParagraphFormat` **en tiempo real** sobre el texto del campo en el lienzo (tamaño, color, fuente, alineación, valign, negrita/cursiva/subrayado, mayúsculas, prefijo/sufijo), sin necesidad de guardar.<br>RN-07.6: todo texto que se dibuja en un PDF (certificado y orden de firma) se normaliza a **NFC**; las tildes y la ñ nunca se reemplazan por cuadros ni por `?`. |
| **Trazabilidad** | UC-03, US-02 |
| **Tests** | `test_paragraph_format_*`, `test_renderer_overflow_shrink`, `test_font_family_whitelist`, `test_font_whitelist.py`, `tests/unit/components/admin/templates/editor/placements-layer.test.tsx` |

---

### RF-08 — Publicación inmutable de plantilla

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe permitir publicar una `TemplateVersion`, marcando `published_at` e impidiendo modificaciones posteriores a sus placements. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-08.1: publicar exige ≥1 `FieldPlacement`.<br>RN-08.2: publicar dos veces → error (INV-01).<br>RN-08.3: post-publicación, INSERT/UPDATE/DELETE sobre placements → error.<br>RN-08.4: la versión **vigente** de un tipo de certificado es explícita (`CertificateType.active_version`); al publicar una versión queda como la vigente (activación automática).<br>RN-08.5: se puede **revertir** activando una versión publicada anterior (`POST /template-versions/{id}/activate`), **sin crear ni duplicar versiones**; los certificados ya emitidos no cambian y las emisiones nuevas usan la vigente. Activar una versión no publicada → error; si no hay vigente, la emisión usa la publicada de mayor número (compatibilidad). |
| **Trazabilidad** | UC-04, US-03, INV-01 |
| **Tests** | `test_publish_*`, `test_immutability_after_publish_*`, `test_activate_*`, `test_issue_uses_active_version` |

---

### RF-09 — Emisión de certificados por lote

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe emitir certificados para todos los `PersonEnrollment` en `pending` de una `Enrollment` en estado `ready`, generando `Certificate` + `VerificationToken` por cada uno. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-09.1: idempotente por `PersonEnrollment` (INV-06).<br>RN-09.2: errores por fila se aíslan.<br>RN-09.3: `data_snapshot` autodescriptivo (INV-08).<br>RN-09.4: render determinista.<br>RN-09.5: el PDF final incluye el QR inyectado antes de calcular el `pdf_sha256` final.<br>RN-09.6: si la inyección del QR falla, el `PersonEnrollment` pasa a `error`; no se emite un certificado sin QR.<br>RN-09.7: en modo sincrónico, `issue_batch` corre dentro de una única transacción atómica (incluido el `SELECT ... FOR UPDATE`); sin ella el lock falla en autocommit y las transiciones de estado no son atómicas.<br>RN-09.8: el schema `data_snapshot.schema.json` viaja empaquetado con la aplicación (`apps/application/issuance/schemas/`), de modo que la emisión no falla con `snapshot_schema_missing` en la imagen de producción.<br>RN-09.9: el PDF del certificado emitido **conserva el PDF de la plantilla como fondo** (superponiendo campos e imágenes) cuando está disponible; si el fondo no es recuperable, se compone sin fondo.<br>RN-09.10: existe un comando de mantenimiento (`manage.py rerender_certificates`) que reconstruye los PDFs de los certificados existentes desde su `data_snapshot` + versión de plantilla (aplica RN-09.9 de forma consistente), **reusando su mismo `VerificationToken`**, actualiza `pdf_sha256` y audita `certificate_rerendered`.<br>RN-09.11: la UI pide **confirmación** antes de emitir un lote (acción irreversible: genera certificados/PDFs).<br>RN-09.12 (emisión asíncrona, ADR-026): si el número de `PersonEnrollment` en `pending` es **mayor** que `ISSUANCE_ASYNC_THRESHOLD` (por defecto 100), `POST /enrollments/{id}/issue` no emite dentro de la request: en una transacción corta valida los mismos guards de RN-09 (`ready`, plantilla publicada), pasa la promoción a `issuing`, encola la tarea Celery `issue_enrollment_batch(enrollment_id)` **después del commit** y responde `202 Accepted` con `{enrollment_id, status: "issuing", mode: "async", total}` y cabecera `Location: /api/v1/enrollments/{id}`. Con `pending` ≤ umbral el comportamiento es el actual (sincrónico, `200` con `BatchResult`, RN-09.7).<br>RN-09.13: la tarea procesa cada `PersonEnrollment` pendiente en **su propia transacción**: bloquea la fila (`SELECT ... FOR UPDATE`) y **vuelve a verificar** dentro de ella que siga en `pending` y sin `Certificate` antes de emitir, de modo que dos ejecuciones concurrentes (redelivery o reencolado) nunca marcan como `error` una fila ya emitida. Así de modo que el avance es visible mientras corre y un fallo a mitad no deshace lo ya emitido. Al no quedar `pending`, la promoción pasa a `issued` y se audita `enrollment_issued` con `{issued, errors, skipped, mode: "async"}`. RN-09.2 (aislamiento por fila) e INV-06 (idempotencia) se mantienen: reintentar o ejecutar dos veces la tarea no duplica certificados.<br>RN-09.14: el progreso se consulta con el endpoint existente `GET /enrollments/{id}` (`status` + `counts`); no se agrega un endpoint de tareas. Los datos viven en PostgreSQL, no en el result backend de Redis.<br>RN-09.15: `POST /enrollments/{id}/issue` sobre una promoción en `issuing` **reencola** la tarea (reanudar un lote interrumpido) y responde `202`; no hay conflicto porque la tarea es idempotente.<br>RN-09.16: solo los errores **de dominio** de una fila se aíslan como `error` (RN-09.2); los errores **de infraestructura** (base de datos o storage caídos) se propagan y la tarea se reintenta con backoff exponencial y un máximo de 3 reintentos; tras agotarlos se registra en el log con nivel `ERROR` y la promoción queda en `issuing` para reanudarse con RN-09.15. Solo una tarea por promoción corre a la vez (bloqueo en Redis por `enrollment_id`, con TTL); el `visibility_timeout` del broker se fija explícitamente en settings, mayor que la duración máxima de un lote.<br>RN-09.17: en la UI, una respuesta `202` muestra "Emisión en curso" con el avance `emitidos/total` y consulta `GET /enrollments/{id}` cada 3 s hasta que el estado deja de ser `issuing`; el botón Emitir queda deshabilitado mientras tanto. Si pasan 2 minutos en `issuing` sin que aumente `counts.issued + counts.error`, la UI muestra "La emisión parece detenida" con un botón "Reanudar" (RN-09.15). La detección es del cliente (sin columna ni migración): un falso positivo es inofensivo porque reanudar es idempotente. Al pasar a `issued`, la UI muestra "Emisión completada."<br>RN-09.18 (cola por entorno, ADR-028): `ISSUANCE_QUEUE` elige `celery` (por defecto) o `cloudflare`. Con `cloudflare` son obligatorios `CF_ACCOUNT_ID`, `CF_QUEUE_ID`, `CF_QUEUES_API_TOKEN` y `QUEUE_SECRET` (mínimo 32 caracteres); si falta alguno o el valor es desconocido, la aplicación no arranca. El mensaje solo lleva `enrollment_id`.<br>RN-09.19: `POST /api/v1/internal/issuance-jobs` es de uso interno: exige `X-Queue-Secret` (403 `queue_forbidden`) y no existe (404) si no hay `QUEUE_SECRET`. No usa la sesión del usuario.<br>RN-09.20: cada llamada emite como máximo `ISSUANCE_CHUNK_SIZE` filas (25). Si quedan pendientes publica el siguiente mensaje; al terminar cierra la promoción y audita los totales del lote completo.<br>RN-09.21: respuestas al consumidor: 200 `done` o `pending`; 200 `rejected` ante un error de dominio (reintentar no sirve; se registra); 409 `locked` si otra ejecución tiene la promoción (bloqueo de 15 min); 503 ante un error de infraestructura. El consumidor confirma solo las respuestas 2xx y reintenta las demás.<br>RN-09.22: si el PDF de la plantilla trae **firmas digitales**, el certificado (y su vista previa) **no las conserva**, ni su sello visible: al escribir los datos quedarían inválidas. Para mostrar una firma se usa una imagen de tipo firma en la plantilla.<br>RN-09.23: con D1 (ADR-029) la emisión va **siempre por la cola**, sea cual sea el número de filas, y cada fila se emite en su propia transacción: una escritura no se puede releer hasta confirmarla. |
| **Trazabilidad** | UC-05, US-04, INV-06, INV-08, ADR-008, ADR-026 |
| **Tests** | `test_issuance_*`, `test_issuance_batch_transaction.py`, `test_snapshot_*`, `test_render_determinism`, `test_qr_injection_required`, `test_issue_keeps_template_background`, `test_rerender_rebuilds_pdf_with_background`, `tests/integration/test_issuance_async.py`, `tests/api/test_enrollments.py::test_issue_*_async_*`, `frontend/tests/unit/components/admin/enrollments/issue-panel.test.tsx` |

---

### RF-10 — Generación de QR por certificado

| Campo | Valor |
|---|---|
| **Descripción** | El sistema debe generar un `VerificationToken` opaco por `Certificate` y una imagen QR que codifique la URL pública `/verify/{token}`, e inyectarla en el PDF final. |
| **Actor** | Sistema |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-10.1: token ≥32 bytes de entropía, único (INV-07).<br>RN-10.2: el token no contiene DNI ni datos identificables.<br>RN-10.3: el QR se inyecta según un `ImagePlacement` cuyo `Asset.kind=qr`.<br>RN-10.4: el QR nunca contiene el DNI ni datos personales en la URL.<br>RN-10.5: el sistema provee un `Asset` QR singleton (`POST /assets/qr`, idempotente) y el editor permite colocar ese placement, para que la emisión no falle por `no_qr_placement`.<br>RN-10.6: en el editor, "Agregar QR" crea a lo sumo un `ImagePlacement` con el asset singleton; si ya está colocado, lo selecciona en vez de duplicarlo, y el `Asset` se renderiza en el lienzo.<br>RN-10.7: el panel de **Recursos** del editor lista solo firma/sello/logo; el QR se agrega con su botón dedicado (asset singleton), para no duplicarlo ni listar assets sin archivo. |
| **Trazabilidad** | UC-05, US-04, INV-07 |
| **Tests** | `test_token_*`, `test_qr_generation_*`, `test_qr_injection_*`, `test_qr_url_has_no_pii`, `test_assets.py::test_ensure_qr_asset_*`, `tests/unit/components/admin/templates/editor/AssetPalette.test.tsx`, `tests/unit/components/admin/templates/editor/placements-layer.test.tsx` |

---

### RF-11 — Verificación pública por DNI

| Campo | Valor |
|---|---|
| **Descripción** | Cualquier persona puede consultar los certificados de un titular ingresando su DNI. La respuesta lista los certificados con tipo, código, fecha y estado, **sin exponer datos personales**. |
| **Actor** | Verificador anónimo |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-11.1: respuesta uniforme aunque el DNI no exista.<br>RN-11.2: no se expone `dni` ni `full_name` en la respuesta.<br>RN-11.3: rate limiting por IP y por DNI; la clave del límite por DNI es un HMAC, nunca el DNI en claro.<br>RN-11.4: validación estricta de formato de DNI antes de consultar la base.<br>RN-11.5: tiempo de respuesta constante entre DNI existente y no existente (anti-timing): las respuestas 200, 404 y 410 de la verificación y descarga públicas duran al menos `PUBLIC_MIN_RESPONSE_MS` (100 ms; 0 desactiva). Los 400 y 429 no se retrasan.<br>RN-11.6: el resumen público incluye `certificate_code` (no PII, impreso en el certificado) junto a tipo, fecha y estado.<br>RN-11.7: la página de búsqueda presenta los resultados en una **tabla accesible** (desktop) y tarjetas (móvil) con estado en lenguaje claro, e incluye las acciones "Ver" (modal) y "Descargar" (RF-15); anuncia el resultado con una región `aria-live` y no depende de la apariencia visual para verificar.<br>RN-11.8: la búsqueda permite **filtrar** los resultados por estado (todos | vigente | revocado) y por tipo de certificado, en el cliente, sin nuevas llamadas al API.<br>RN-11.9: la búsqueda permite **exportar a CSV** los resultados (filtrados), con codificación UTF-8 y escape correcto de comas/comillas; el archivo se nombra con el DNI consultado.<br>RN-11.10: la tabla pagina los resultados en el cliente con tamaños seleccionables 5/10/15/20/100 (default **5** para la búsqueda pública) y navegación anterior/siguiente, reiniciando a la página 1 al cambiar filtros o tamaño.<br>RN-11.11 (caché de verificación, ADR-026): el resultado de la consulta por DNI (lista de resúmenes, **incluido el resultado vacío**) se guarda en Redis y las consultas siguientes se responden desde ahí sin leer PostgreSQL. La clave del caché de verificación **no contiene el DNI en claro**: es un HMAC-SHA256 con una clave derivada de `SECRET_KEY`. (Deuda conocida: la clave del throttle por DNI, RN-11.3, sí contiene el DNI; el payload cacheado contiene los tokens públicos de los certificados, igual que la respuesta.)<br>RN-11.12: el caché **solo se renueva cuando un administrador cambia datos** que aparecen en la verificación: emitir, re-renderizar o revocar un certificado, o editar el tipo de certificado, la plantilla o la persona. Cada cambio reemplaza la **generación** del caché (un valor aleatorio, no un contador) **después del commit**; las claves de generaciones anteriores dejan de usarse, y si la generación se pierde (reinicio de Redis) se crea otra aleatoria, sin resucitar entradas viejas. La generación se lee **antes** de consultar PostgreSQL y el resultado se guarda bajo esa misma generación, para que una lectura concurrente con un commit no publique datos viejos. La invalidación se reintenta 3 veces; si falla, se registra como `ERROR`. La revocación se refleja en la siguiente consulta (RF-13). TTL: `VERIFICATION_CACHE_TTL` 1 h para resultados positivos (acota el peor caso si una invalidación falla) y `VERIFICATION_CACHE_NEGATIVE_TTL` 5 min para DNI o token inexistentes (acota la memoria ante enumeración).<br>RN-11.13: el caché **no reemplaza** la auditoría ni el rate limiting: cada consulta, venga o no del caché, genera su fila en `AuditLog` (RNF-25) y pasa por los throttles (RN-11.3).<br>RN-11.14: si Redis no está disponible, la consulta se resuelve desde PostgreSQL y se registra un `WARNING`; nunca devuelve 500 por el caché. (Deuda conocida: RN-11.5 y RN-12.5, tiempo constante, no tienen implementación ni test; el caché agrega una diferencia de tiempo entre acierto y fallo que revela "consultado hace poco", no la existencia del DNI.) |
| **Trazabilidad** | UC-08, US-05, ADR-026 |
| **Tests** | `test_verify_by_dni_*`, `test_verify_privacy_*`, `test_rate_limit_dni`, `test_verify_uniform_response`, `test_verify_constant_time`, `tests/integration/test_verification_cache.py`, `tests/unit/components/public/HomeSearch.test.tsx`, `tests/unit/lib/csv.test.ts`, `tests/unit/lib/public/certificates.test.ts` |

---

### RF-12 — Verificación pública por QR

| Campo | Valor |
|---|---|
| **Descripción** | Cualquier persona puede escanear el QR de un certificado y ver su estado (válido o revocado) sin exponer datos personales. |
| **Actor** | Verificador anónimo |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-12.1: token expirado → 410.<br>RN-12.2: token inválido → 404 con mensaje uniforme.<br>RN-12.3: incrementa `scan_count`.<br>RN-12.4: si el certificado está revocado, se muestra el motivo.<br>RN-12.5: 404 y 410 son indistinguibles en tiempo de respuesta.<br>RN-12.6: el QR codifica la URL pública **del frontend** `{PUBLIC_BASE_URL}/verify/{token}`, donde `PUBLIC_BASE_URL` es el origen público del frontend (no el del API); la página de verificación ofrece ver el certificado en un modal y descargarlo.<br>RN-12.7 (caché, ADR-026): la resolución del token (datos del certificado, revocación y `expires_at`) usa el mismo caché e invalidación que RN-11.11..RN-11.14, con la clave `HMAC-SHA256(SECRET_KEY, token)`. La **expiración se evalúa en cada request** con la hora actual (RN-12.1), nunca se cachea la decisión. `scan_count` (RN-12.3) y la auditoría se registran en cada request; incrementar `scan_count` **no** invalida el caché. |
| **Trazabilidad** | UC-09, US-06, INV-07, ADR-026 |
| **Tests** | `test_verify_by_token_*`, `test_scan_count_*`, `test_token_error_constant_time`, `tests/integration/test_verification_cache.py`, `tests/unit/components/public/TokenVerification.test.tsx` |

---

### RF-13 — Revocación de certificado

| Campo | Valor |
|---|---|
| **Descripción** | El Administrador puede revocar un certificado indicando un motivo. La revocación se refleja inmediatamente en la verificación pública. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-13.1: no se puede revocar dos veces.<br>RN-13.2: el QR sigue resolviendo, pero indica revocación.<br>RN-13.3: la revocación queda auditada con actor, motivo y timestamp.<br>RN-13.4: la idempotencia resiste la concurrencia: si dos revocaciones pasan el chequeo previo, la restricción `OneToOne` se traduce en `already_revoked` (409), nunca en un 500.<br>RN-13.5: el listado de certificados del admin muestra información relevante (titular, tipo y código) en lugar de UUIDs. |
| **Trazabilidad** | UC-06, US-07 |
| **Tests** | `test_revocation_*`, `test_revocation_repository.py` |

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
| **Descripción** | El Administrador y el Verificador (interesado, con token válido) pueden ver y descargar el PDF del certificado. |
| **Actor** | Administrador, Verificador anónimo |
| **Prioridad** | SHOULD |
| **Reglas de negocio** | RN-15.1: el PDF descargado tiene el mismo `pdf_sha256` que el emitido.<br>RN-15.2: los certificados revocados también se pueden descargar; en v1 sin marca de agua (el estado se indica en la verificación, RN-15.5).<br>RN-15.3: la descarga pública solo es posible con token válido (404/410 igual que la verificación).<br>RN-15.4: la descarga pública es `GET /api/v1/public/certificates/{token}/download` (sin sesión de administrador, con rate limiting por IP).<br>RN-15.5: la página de verificación por token muestra botones "Ver certificado" (modal) y "Descargar certificado" para el interesado.<br>RN-15.6 (ADR-026): las descargas (pública y de administrador) responden con `ETag: "{pdf_sha256}"` y `Cache-Control: private, no-cache`. Si la request trae `If-None-Match` igual al ETag vigente, responde `304 Not Modified` **sin leer el archivo del storage** y sin cuerpo. La request sigue validando el token, contando `scan_count` y auditándose (RN-15.3, RNF-25). Si el PDF se re-renderiza (RN-09.10), su `pdf_sha256` cambia y el navegador descarga la versión nueva.<br>RN-15.7: los PDFs **no** se guardan en Redis: se leen del storage (ADR-006), donde ya están generados desde la emisión. |
| **Trazabilidad** | UC-05, UC-09, US-04, US-06, ADR-026 |
| **Tests** | `test_download_certificate_*`, `tests/integration/test_public_download.py`, `tests/api/test_download_etag.py`, `tests/unit/components/public/TokenVerification.test.tsx` |

---

### RF-16 — Reintento de emisión fallida

| Campo | Valor |
|---|---|
| **Descripción** | El Administrador puede reintentar la emisión de `PersonEnrollment` en estado `error`, después de corregir los datos. |
| **Actor** | Administrador |
| **Prioridad** | SHOULD |
| **Reglas de negocio** | RN-16.1: el reintento solo aplica a `PersonEnrollment` en `error`.<br>RN-16.2: al reintentar, vuelve a `pending` y se procesa de nuevo.<br>RN-16.3: antes de reintentar se pueden corregir los datos del titular con `PATCH /persons/{id}` (nombre/DNI/email); el DNI no puede duplicarse (INV-05, → 409 `dni_already_exists`). |
| **Trazabilidad** | UC-05, US-04 |
| **Tests** | `test_retry_failed_person_enrollment`, `test_retry_non_error_returns_409`, `test_update_person_data`, `test_update_person_duplicate_dni_returns_409` |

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
| **Reglas de negocio** | RN-18.1: la vista previa conserva el PDF subido como **fondo** de la plantilla (incluso si `pdf_presigned=false`), superponiendo los campos e imágenes; si el fondo no está disponible, degrada a la composición sin fondo.<br>RN-18.2 (T-243): la vista previa dibuja un **QR simulado** en el placement QR, generado con el mismo generador que la emisión y una URL de muestra (`{PUBLIC_BASE_URL}/verify/VISTA-PREVIA`). El QR real de cada certificado se genera al emitir. |
| **Trazabilidad** | UC-03, US-02 |
| **Tests** | `test_preview_returns_pdf`, `test_preview_includes_uploaded_background`, `test_render_with_background_overlays_base_pdf` |

---

### RF-19 — Autenticación de administrador

| Campo | Valor |
|---|---|
| **Descripción** | El sistema autentica al Administrador mediante JWT con rotación de refresh, blacklist de tokens, política de expiración corta y almacenamiento seguro. |
| **Actor** | Administrador |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-19.1: `access` expira a los 30 min, sin pasar nunca el fin de la sesión.<br>RN-19.2: la sesión dura como máximo 12 h desde el login; renovar no extiende ese plazo.<br>RN-19.3: rotación obligatoria de refresh en cada uso (RTR).<br>RN-19.4: reuso de un refresh ya usado → revocar todas las sesiones del usuario, auditar `refresh_reuse_detected` y forzar re-login.<br>RN-19.5: cambio de password → dejan de valer todos los access y refresh del usuario.<br>RN-19.6: logout → se revoca la sesión (`sid`) en base de datos; ningún access ni refresh emitido en ella vuelve a valer, aunque no haya expirado.<br>RN-19.7: tokens transmitidos solo por HTTPS (TLS 1.2+).<br>RN-19.8: tokens en cookie `httpOnly` + `Secure` + `SameSite=Strict`; nunca en localStorage/sessionStorage.<br>RN-19.9: el header `Authorization` nunca se loguea ni aparece en errores.<br>RN-19.10: algoritmo de firma HS256 con secreto ≥ 256 bits, o RS256 con rotación de claves y `kid`.<br>RN-19.11: el panel renueva el access automáticamente (cada 20 min y ante un 401), sin interrumpir al usuario y sin dos renovaciones simultáneas entre pestañas. |
| **Controles ISO 27001** | A.5.15, A.5.17, A.8.5 |
| **Trazabilidad** | RF-19, RNF-05, RNF-07, RNF-20, RNF-21, RNF-22, RNF-23, RNF-28, RNF-29, RNF-30 |
| **Tests** | `tests/api/test_auth_session.py`, `frontend/tests/unit/lib/session.test.ts`, `test_tokens_in_httponly_cookie`, `test_authorization_header_not_logged` |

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
| **Reglas de negocio** | RN-22.1: solo certificados `issued` (nunca `revoked`).<br>RN-22.2: destinatario = email del participante; sin email → `skipped: missing_email`.<br>RN-22.3: idempotente por `(certificate_id, email)`; no reenvía salvo `force=true`.<br>RN-22.4: errores por destinatario aislados; no abortan el lote.<br>RN-22.5: el email NO adjunta el PDF: incluye un enlace de verificación/descarga con botón (T-225). Enviar el PDF retrasaba el lote y el enlace basta para verificar.<br>RN-22.6: requiere configuración SMTP válida; si no → 409 `email_not_configured`.<br>RN-22.7: respeta el rate limit de envío (RNF-39).<br>RN-22.8: la credencial SMTP nunca se expone al cliente (RNF-40).<br>RN-22.9: cada intento → `EmailLog` + `AuditLog` (RNF-41, INV-10).<br>RN-22.10: lotes grandes → Celery (fase 2); pequeños → síncrono con timeout.<br>RN-22.11: tanto el envío de prueba (`POST /email-settings/test`) como el envío de certificados usan las credenciales SMTP guardadas en `EmailSettings` (host, puerto, usuario, contraseña descifrada, TLS), nunca la configuración global de Django (`EMAIL_HOST`/`EMAIL_BACKEND`). |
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
| **Reglas de negocio** | RN-23.1: `/` no requiere autenticación.<br>RN-23.2: el buscador usa `/public/verify?dni=` y hereda rate limiting y anti-enumeración (RF-20, RNF-24).<br>RN-23.3: `/verify` redirige (301) a `/`.<br>RN-23.4: `/verify/{token}` permanece para el QR (US-06).<br>RN-23.5: el footer con enlace "Acceso administrativo" solo se muestra en el layout público, nunca en `/admin`.<br>RN-23.6: enlace accesible (texto claro, foco visible, contraste AA).<br>RN-23.7: el footer público es un landmark `contentinfo` con un bloque de identificación del sistema (nombre + descripción breve de la verificación), una navegación secundaria etiquetada ("Enlaces del pie de página") con "Buscar certificados" y "Acceso administrativo".<br>RN-23.8: el aviso de derechos muestra el año actual de forma dinámica (`© {año} …`).<br>RN-23.9: el footer se apila en una sola columna en móvil (≥ 16px de margen lateral) y en fila en escritorio, sin scroll horizontal.<br>RN-23.10: la tarjeta de búsqueda se superpone al hero (`-mt-8`) y se posiciona (`relative z-10`) para quedar por encima de la sección hero y demás elementos. |
| **Controles ISO 27001** | A.8.16 |
| **Trazabilidad** | UC-08, US-05, US-06, RNF-12, RNF-24 |
| **Tests** | `test_home_public_render`, `test_verify_redirects_to_home`, e2e `home.spec.ts` |

---

### RF-24 — Personalización visual (color primario y logo)

| Campo | Valor |
|---|---|
| **Descripción** | El administrador configura el color primario de la interfaz y el logo del sistema. Sin logo cargado se sirve el logo por defecto del sistema. Los datos visuales son públicos para las páginas de verificación y login. |
| **Reglas de negocio** | RN-24.1: `primary_color` en formato `#RRGGBB`; se guarda en el singleton `ThemeSettings` (`id = 1`).<br>RN-24.2: el logo es un `Asset` de tipo `logo`; `logo_asset_id = null` restaura el logo por defecto.<br>RN-24.3: `logo_url` lleva un parámetro de versión que cambia con cada logo, para no mostrar imágenes viejas.<br>RN-24.4: el logo público se sirve con `Cache-Control: no-cache` (debe revalidarse). |
| **Trazabilidad** | US-12, RF-25, INV-13 |
| **Verificación** | `backend/tests/api/test_theme_settings.py`, `backend/tests/api/test_theme_logo.py`, `backend/tests/api/test_theme_logo_cache.py`, `frontend/tests/unit/components/admin/settings/branding-logo.test.tsx`, `frontend/tests/unit/lib/api/resources/theme.test.ts` |
| **Prioridad** | MUST |

---

### RF-25 — Identidad institucional configurable

| Campo | Valor |
|---|---|
| **Descripción** | El administrador configura la identidad de la entidad emisora sin tocar código: nombre, autor de los PDF generados, asunto y cuerpo de los correos de certificados, y color y logo (ya existentes). El despliegue sirve a una sola entidad (no multi-tenant, WON'T-01). |
| **Reglas de negocio** | RN-25.1: singleton `InstitutionSettings` (`id = 1`, CHECK constraint). Sin fila, se usan valores neutros.<br>RN-25.2: valores por defecto neutros: nombre "Sistema de Generación de Certificados", autor "Certificate System", productor "Certificate System", asunto "Tu certificado está disponible", cuerpo "Puede verificar la autenticidad de su certificado en el siguiente enlace.
{verification_url}". Ninguno nombra una institución.<br>RN-25.3: `entity_name` hasta 150 caracteres, sin caracteres de control; vacío equivale al valor por defecto.<br>RN-25.4: `pdf_author` hasta 120 caracteres, sin caracteres de control; vacío equivale a "Certificate System".<br>RN-25.5: `certificate_email_subject` obligatorio, hasta 150 caracteres, sin caracteres de control (evita inyección de cabeceras).<br>RN-25.6: `certificate_email_body` obligatorio, hasta 2000 caracteres. Debe contener `{verification_url}` y solo admite `{entity_name}`, `{full_name}`, `{verification_url}` sin conversiones (`!x`), sin especificadores de formato (`:x`) y sin campos vacíos o posicionales (`{}`, `{0}`). Un cuerpo que no se puede renderizar es error de validación.<br>RN-25.7: errores de validación = `DomainError` con código en inglés y mensaje en español; se responden como 400 `application/problem+json`.<br>RN-25.8: autor, productor y título del PDF se toman de la configuración al emitir y al re-renderizar. Los certificados ya emitidos conservan su `pdf_sha256` hasta re-renderizarse.<br>RN-25.9: el nombre de la entidad se expone públicamente solo en `GET /public/institution-settings`, que devuelve únicamente `entity_name`.<br>RN-25.10: `from_name` de la configuración de correo se usa en la cabecera `From`.<br>RN-25.11: `/admin/settings/institution` es la única pantalla de identidad: contiene la sección de identidad visual (color y logo de `ThemeSettings`) y la sección de textos institucionales.<br>RN-25.12: datos de contacto opcionales: `contact_email` (formato de correo, hasta 254 caracteres), `contact_phone` (hasta 30 caracteres: dígitos, espacios y `+ - ( ) .`), `website` (hasta 200 caracteres, debe empezar por `http://` o `https://`) y `address` (hasta 200 caracteres). Vacío = no se muestra. Ningún campo admite caracteres de control. Errores: `contact_email_invalid`, `contact_phone_invalid`, `website_invalid`, `address_too_long`, `contact_invalid_characters`.<br>RN-25.13: el pie del correo de certificado muestra los datos de contacto no vacíos (correo como `mailto:`, web como enlace, teléfono y dirección como texto), escapados. Sin datos de contacto no se muestra el bloque. Lo usan el envío real y la vista previa, con la misma función de render.<br>RN-25.14: `POST /institution-settings/preview` recibe un borrador con los mismos campos que el `PUT`, devuelve `text/html` con el correo renderizado (persona y enlace de muestra, logo y color del tema actuales) y requiere autenticación. No guarda nada, no envía correo y responde 400 `application/problem+json` si el borrador no es válido.<br>RN-25.15: en `/admin/settings/institution`, la sección "Vista previa del correo" muestra ese HTML en un marco aislado sin scripts. Se actualiza al cambiar los campos (pausa de 500 ms), sin guardar los cambios.<br>RN-25.16: cada correo de certificado lleva dos partes, HTML y texto plano, con el mismo contenido. La parte de texto incluye saludo, cuerpo, enlace de verificación, datos de contacto no vacíos y aviso de mensaje automático. Nunca contiene etiquetas HTML.<br>RN-25.17: la plantilla HTML se ve bien en móvil: ancho máximo de 560 px, bloques que se ajustan a una columna en pantallas de hasta 600 px, datos de contacto etiquetados (Correo, Teléfono, Web, Dirección) y texto de vista previa (preheader) que resume el correo.<br>RN-25.18: la vista previa tiene un selector de vista Escritorio (560 px) y Móvil (390 px), con altura suficiente para ver el pie completo sin hacer scroll dentro del marco.<br>RN-25.19: el pie público (identificación y aviso de derechos) y el título de la pestaña muestran `entity_name` de `GET /public/institution-settings`. Si la consulta falla o tarda, se muestra el nombre por defecto.<br>RN-25.20: la barra lateral del panel tiene el enlace "Identidad" a `/admin/settings/institution`.<br>RN-25.21: las consultas que Next hace desde el servidor (tema y nombre) usan la URL interna del backend (`BACKEND_URL`) y reenvían el host público; nunca una ruta relativa. |
| **Trazabilidad** | US-12, RF-22, RF-24, RNF-03, ADR-024, ADR-025 |
| **Verificación** | Pruebas `backend/tests/unit/test_institution_identity.py`, `backend/tests/unit/test_pdf_metadata_configured.py`, `backend/tests/api/test_institution_settings_api.py`, `backend/tests/integration/test_issuance_metadata.py`, `backend/tests/integration/test_email_sending.py`, y `frontend/tests/unit/app/admin/settings/institution-page.test.tsx`. |
| **Prioridad** | MUST |

### RF-26 — Orden de emisión firmada con DNI electrónico (PAdES)

| Campo | Valor |
|---|---|
| **Descripción** | Una o varias personas autorizadas (de 1 a 4) firman **una sola vez** con su DNI electrónico (DNIe) de RENIEC una **orden de emisión** de la promoción. Con la orden autorizada, el sistema genera todos los certificados de forma automática, como hoy, sin firmar ni subir cada certificado. La validez de cada certificado se apoya en la orden firmada y en una prueba de pertenencia al lote. El modo actual (sello visual institucional) sigue disponible como alternativa y respaldo. |
| **Actor** | Administrador (firmante autorizado) |
| **Prioridad** | MUST |
| **Reglas de negocio** | RN-26.1: existen dos modos: sello visual institucional (actual, por defecto) y orden de emisión firmada. `InstitutionSettings.signed_order_required` (por defecto `false`) decide si la emisión exige una orden autorizada.<br>RN-26.2 (respaldo): con `signed_order_required=false` la emisión funciona exactamente como hoy (RF-09, RF-10). Si falla el lector, el DNIe o la herramienta de firma, el administrador puede desactivar el requisito y emitir con el sello visual. La emisión nunca depende del lector.<br>RN-26.3: la orden se crea sobre una promoción en estado `ready` y solo cubre a sus participantes pendientes (no es retroactiva). Contiene entidad, tipo de certificado, versión de plantilla (id y `pdf_sha256`), cantidad de participantes, `data_root`, fecha y un código de orden. El sistema genera con eso un PDF de una hoja, determinista.<br>RN-26.4: `data_root` es la raíz de un árbol de Merkle SHA-256. Cada hoja es `SHA-256(order_salt ‖ JSON canónico de los datos estables del participante)`, ordenadas por id de `PersonEnrollment`. `order_salt` es aleatorio (≥ 16 bytes), privado y se guarda en el servidor: impide adivinar un DNI a partir de las pruebas. Los datos estables excluyen la fecha de emisión. Se usa la construcción de RFC 6962/9162 (hojas con prefijo 0x00, nodos con 0x01, árbol que parte en la mayor potencia de dos menor que n). La raíz no compromete el tamaño: este lo fija la cantidad de participantes de la orden firmada.<br>RN-26.5: el PDF de la orden es de autoría del sistema y se guarda con su `pdf_sha256`. Cada firma importada debe tener la versión guardada anterior como prefijo exacto (las firmas PAdES son actualizaciones incrementales); el emparejamiento es por contenido, nunca por el nombre del archivo.<br>RN-26.6: antes de aceptar una firma, el servidor valida el certificado del firmante: cadena hasta una raíz de la TSL de INDECOPI, vigencia, uso de clave `nonRepudiation` y no revocación (OCSP o CRL). Si no se puede comprobar la revocación se rechaza (`signer_revocation_unknown`), salvo tolerancia explícita y auditada.<br>RN-26.7: la firma debe verificar sobre el PDF resultante (`ByteRange` completo, resumen coincidente y certificado igual al validado); si no, no se guarda (`signature_invalid`).<br>RN-26.8: el firmante debe estar registrado como `Signer` (DNI único y huella del certificado); un DNIe válido pero no registrado se rechaza (`signer_not_authorized`). Un espacio puede designar un `Signer` concreto.<br>RN-26.9 (bloqueo): con la orden en espera o autorizada, cambiar participantes, campos o plantilla de la promoción **anula** la orden (`void`), se audita y se debe crear otra.<br>RN-26.10: con `signed_order_required=true`, `POST /enrollments/{id}/issue` exige una orden autorizada (`signed_order_required`). Al emitir, cada `Certificate` guarda `order_id`, `order_leaf_index` y `order_proof` (hermanos de Merkle) y la hoja recalculada debe coincidir con `data_root`; si no, esa fila falla con `order_data_mismatch` sin afectar al resto (RN-09.2).<br>RN-26.11: importar la misma firma dos veces no duplica nada (idempotente); un PDF no emparejado, alterado o de firmante no autorizado se rechaza con su motivo.<br>RN-26.12: la importación limita tamaño, exige `%PDF-` y rechaza PDFs con JavaScript (RNF-31) y rutas peligrosas (RNF-34).<br>RN-26.13: se audita `issuance_order_created`, `issuance_order_signed`, `issuance_order_authorized`, `issuance_order_voided`, `issuance_order_sign_failed`, `signer_registered` y `signer_removed`, con el DNI del firmante y la huella del certificado, nunca el PIN.<br>RN-26.14: la UI guía el flujo (crear la orden, descargar el PDF, firmarlo, subirlo) y muestra "n de N firmas" y quién falta. Los intentos de PIN los controla la herramienta de firma; el sistema avisa que tras agotarlos el DNIe solo lo desbloquea RENIEC.<br>RN-26.15: con ReFirma PDF 1.6 el PIN y la declaración "ACEPTO" se piden una vez por archivo firmado (T-266); la orden es un solo archivo por firmante.<br>RN-26.16: cada orden exige de **1 a 4 firmas** (`required_signatures`, mínimo 1, máximo 4, por defecto 1). El tope de 4 es una constante del dominio (una hoja y una logística de firmantes razonables); subirlo requiere cambiar la spec.<br>RN-26.17: cada firma ocupa un espacio numerado con un cargo (por ejemplo "Director") y, opcionalmente, un `Signer` designado. Los espacios se definen al crear la orden.<br>RN-26.18: las firmas son **secuenciales** (la firma k cubre las k-1 anteriores) y un mismo `Signer` no firma dos espacios de la misma orden.<br>RN-26.19: el estado de la orden se **deriva** de sus firmas (`awaiting_signatures` de 0 a N-1, `authorized` con N de N) más la marca `void`; no se almacena (regla de estado derivado del glosario). Un fallo en la firma k conserva las anteriores.<br>RN-26.20: cada firma se valida por separado (RN-26.6, RN-26.7) y se audita con su espacio y su firmante.<br>RN-26.21: la verificación pública de un certificado emitido bajo orden muestra "Emitido bajo la orden {código}, firmada por {nombre}, {cargo}, {fecha}" (n de N), el enlace al PDF firmado de la orden y el resultado de la prueba de pertenencia (recalculada por el servidor). Nunca muestra DNI, ubicación ni datos del equipo (RN-26.28). Un certificado emitido sin orden no cambia.<br>RN-26.22: el sistema no impone una herramienta de firma: acepta cualquier PDF firmado en PAdES con DNIe que cumpla RN-26.25 (probado con ReFirma PDF 1.6). La integración web de Firma Perú y el agente local quedan bloqueados (requieren credenciales de la PCM y documentación de RENIEC).<br>RN-26.23: tras agotarse el plazo de la sesión, el administrador puede retomar una orden en espera; las firmas ya importadas se conservan.<br>RN-26.24: la confianza sale de la TSL oficial de INDECOPI y de las CRL de RENIEC, con caché y reintento; si la TSL no está vigente o su integridad no verifica, se rechaza (`trust_list_unavailable`).<br>RN-26.25 (perfil aceptado, medido con ReFirma PDF 1.6 y DNIe 3.0): `SubFilter` `ETSI.CAdES.detached` o `adbe.pkcs7.detached`, resumen SHA-256 o superior, RSA ≥ 2048, atributo `signingCertificateV2`, certificado con `nonRepudiation` emitido por una CA de la TSL. La raíz puede no venir incrustada: se completa la cadena con la TSL y la AIA. Se aceptan firmas sin sello de tiempo (PAdES-B-B).<br>RN-26.26: sin sello de tiempo, `signed_at` es la hora de importación y `signed_at_source=system`; con sello válido se usa su hora (`tsa`). `signingTime` lo declara el firmante y no prueba la fecha.<br>RN-26.27: la revocación se consulta por OCSP (`ocsp.reniec.gob.pe`) y, si falla, por CRL; el resultado y la hora de consulta se guardan con la firma.<br>RN-26.28: la verificación pública y la descarga no exponen `Location`, `ContactInfo`, la IP ni el nombre del equipo del firmante, ni su DNI.<br>RN-26.29: la validez del certificado del firmante se evalúa al firmar. Si después vence o se revoca, la orden y los certificados emitidos no se invalidan solos; el administrador puede revocar certificados (RF-13).<br>RN-26.30: al crear la orden se guarda una hoja comprometida por participante (`OrderLeaf`, solo inserción por trigger). Al emitir, cada fila recalcula su hoja con la sal de la orden y la compara con la guardada y con `data_root`; solo las filas que no coinciden (o que no estaban en la orden) fallan con `order_data_mismatch`, y la hoja y la prueba de Merkle se guardan en el certificado. Con el requisito activo y sin orden autorizada, `POST /enrollments/{id}/issue` responde 409 `signed_order_required` antes de tocar la promoción.<br>RN-26.30 (decisión aceptada 2026-12-13): la validez de cada certificado se apoya en la orden firmada y en la prueba de pertenencia; el PDF individual **no** lleva su propia firma PAdES.<br>RN-26.31: la interfaz **muestra esta limitación** en el panel de la orden de emisión y, al subir el PDF de una plantilla, avisa que sus firmas digitales no pasan a los certificados (RN-09.22). |
| **Controles ISO 27001** | A.5.17, A.8.5, A.8.15, A.8.24 |
| **Trazabilidad** | US-13, UC-11, INV-15, INV-16, RF-09, RF-11, RF-12, RF-13, RF-14, ADR-027, RNF-46 |
| **Verificación** | Pruebas `backend/tests/unit/test_signature_domain.py`, `backend/tests/unit/test_merkle_tree.py`, `backend/tests/unit/test_issuance_order_pdf.py`, `backend/tests/integration/test_issuance_order_service.py`, `backend/tests/integration/test_issuance_signed_order.py`, `backend/tests/api/test_signers.py`, `backend/tests/api/test_issuance_orders_api.py` y pruebas del frontend de la orden. La lectura real del DNIe fue la prueba manual T-266. |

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
| **Verificación** | Benchmark con datos de 50.000 certificados. Tácticas: caché de verificación en Redis invalidado por cambios del administrador (RN-11.11..RN-11.14, RN-12.7) y `ETag`/`304` en descargas (RN-15.6), ADR-026. |
| **Trazabilidad** | OBJ-02, RF-11, RF-12, ADR-026 |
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
| **Métrica** | Cambiar de filesystem a S3 requiere solo modificar `STORAGE_BACKEND`; cero cambios de código. La base de datos y la caché gestionadas también se eligen solo por variables: `POSTGRES_SSLMODE`/`POSTGRES_SSLROOTCERT` (TLS verificado), `DB_POOLED=true` (pooler en modo transacción: sin cursores de servidor) y `CACHE_BACKEND=database` (caché en PostgreSQL, sin Redis, con al menos 100 000 entradas para no descartar límites de tasa ni bloqueos). Sin esas variables nada cambia; un `CACHE_BACKEND` desconocido impide el arranque. |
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
| **Métrica** | Tokens en cookie `httpOnly` + `Secure` + `SameSite=Strict`. Cero uso de `localStorage`/`sessionStorage`. El `path` de las cookies incluye `APP_BASE_PATH` (p. ej. `/cert/api` y `/cert/api/v1/auth`); sin base path son `/api` y `/api/v1/auth`. Si no lo incluye, el navegador no envía la cookie bajo el base path y el login falla (T-238). |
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
| **Verificación** | Test de headers en cada respuesta. Las páginas HTML las sirve Next.js (no Django): `next.config.ts` aplica `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` y `Referrer-Policy: no-referrer` a todas las rutas, y `Strict-Transport-Security` solo en el build de producción (T-239). CSP: `middleware.ts` envía una política con nonce por petición (`script-src` sin `unsafe-inline`; `object-src 'none'`, `frame-ancestors 'none'`, `base-uri` y `form-action` propios). `style-src` admite `unsafe-inline` (tema dinámico y editor) y `unsafe-eval` solo existe en desarrollo (`tests/unit/lib/csp.test.ts`, T-258). |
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
| **Verificación** | Test E2E del `PdfViewerDialog`. El worker de pdf.js (visor y editor de plantillas) se sirve bajo `APP_BASE_PATH` (`/cert/pdf.worker.min.mjs`); una ruta fija a la raíz da 404 y el PDF no se renderiza (T-240). |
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

### RNF-44 — Interfaz adaptable a cualquier dispositivo

| Campo | Valor |
|---|---|
| **Categoría** | Usability — Adaptability |
| **Métrica** | Todas las vistas (admin y públicas) se adaptan a anchos de 320px–1920px sin scroll horizontal: el contenido reflowa (tablas → tarjetas o scroll contenido), y filtros, paginación y acciones se reorganizan en pantallas pequeñas; objetivos táctiles ≥ 44px. Las tablas de administración y la API inician en **10 filas por página**; la búsqueda pública de certificados inicia en **5**. |
| **Verificación** | Tests de componente (estructura desktop/móvil) y revisión E2E en viewports móvil y escritorio. |
| **Trazabilidad** | RF-11, RNF-16, US-05 |
| **Prioridad** | SHOULD |

### RNF-46 — Secreto y aislamiento de la clave del firmante

| Campo | Valor |
|---|---|
| **Categoría** | Security — Confidentiality, Non-repudiation |
| **Métrica** | 0 apariciones del PIN, de la clave privada o de la firma cruda en logs, auditoría, base de datos o respuestas HTTP. El agente local escucha solo en `127.0.0.1` y rechaza orígenes fuera de la lista blanca. Una firma solo se acepta si su cadena, vigencia y revocación se validaron (RN-26.6). |
| **Verificación** | Pruebas de que ningún log ni `AuditLog` contiene el PIN; prueba del agente con origen no autorizado; prueba de rechazo con certificado vencido, revocado o de raíz no confiable. |
| **Trazabilidad** | RF-26, ADR-027 |
| **Prioridad** | MUST |

### RNF-47 — Persistencia compatible con Cloudflare D1

| Campo | Valor |
|---|---|
| **Categoría** | Portability — Adaptability |
| **Métrica** | El esquema se crea sobre SQLite (motor de D1) y los invariantes INV-01, INV-09, INV-14 e INV-15 se rechazan desde la base de datos. Ninguna restricción `CHECK` usa `REGEXP` (D1 no la tiene): los formatos de DNI, huella, raíz, sal y hoja se rechazan igual en PostgreSQL y en SQLite. Ninguna escritura de un caso de uso queda aplicada a medias: las de una transacción se aplican juntas o no se aplican, y si se pierde el bloqueo de un registro no se aplica ninguna. |
| **Verificación** | Suite con `config.settings.test_sqlite`; `make test-d1-engine` (motor de D1); `make d1-flows` (D1 local); prueba contra una base D1 real. |
| **Trazabilidad** | ADR-029 |
| **Prioridad** | MUST |

### RNF-45 — Documentación navegable de la aplicación (wiki)

| Campo | Valor |
|---|---|
| **Categoría** | Maintainability — Analyzability |
| **Métrica** | La wiki en `docs/wiki/` cubre el 100% de: RF-01..RF-23, RNF-01..RNF-45, INV-01..INV-12, ADR-001..ADR-024, cada ruta `frontend/app/**/page.tsx`, cada endpoint de `docs/api/openapi.yaml` y cada modelo de `backend/apps/persistence/models/`. Todos los wikilinks `[[...]]` resuelven a una página existente y ninguna página queda sin entrada en `index.md`. Cada página tiene frontmatter YAML con `title` y `type`. |
| **Verificación** | `backend/tests/unit/test_llm_wiki.py` (automatizado, parte de `make test-unit`). |
| **Trazabilidad** | RNF-13, AGENTS.md (SDD + TDD) |
| **Prioridad** | SHOULD |

---

### Resumen de RNF

| Categoría ISO 25010 | RNFs |
|---|---|
| Performance Efficiency | RNF-01, RNF-02, RNF-18, RNF-38 |
| Reliability | RNF-04, RNF-19 |
| Security | RNF-05..RNF-10, RNF-20..RNF-37, RNF-39..RNF-41 |
| Usability | RNF-11, RNF-12, RNF-17, RNF-42, RNF-44 |
| Maintainability | RNF-13, RNF-43, RNF-45 |
| Portability | RNF-14 |
| Scalability | RNF-15 |
| Compatibility | RNF-16 |
| Functional Correctness | RNF-03 |

**Prioridad**:
- MUST: 30
- SHOULD: 9
- COULD: 2

---

## Parte D — Matriz de trazabilidad completa

| OBJ | RF | RNF | UC | US | INV | Tests |
|---|---|---|---|---|---|---|
| OBJ-01 | RF-09, RF-10, RF-13, RF-21 | RNF-03, RNF-05, RNF-10, RNF-24 | UC-05, UC-06 | US-04, US-07 | INV-06, INV-07, INV-08 | `test_issuance_*`, `test_token_*`, `test_render_determinism` |
| OBJ-02 | RF-11, RF-12, RF-15, RF-20, RF-23 | RNF-02, RNF-04, RNF-12, RNF-24, RNF-25, RNF-44 | UC-08, UC-09 | US-05, US-06 | — | `test_verify_by_dni_*`, `test_verify_by_token_*`, `test_rate_limit_*` |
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
| WON'T-03 | ~~Firma digital PAdES~~ | **Retirado**: ahora es RF-26 (firma con DNIe, ADR-027). |
| WON'T-04 | ~~Firma por persona~~ | **Retirado**: RF-26 permite firmar con el DNIe de cada firmante autorizado; el sello visual institucional sigue disponible. |
| WON'T-05 | ~~Envío por email~~ | **Retirado**: ahora es RF-22 (Iteración 9, post-F7). |
| WON'T-06 | API pública para integraciones | Solo verificación. |
| WON'T-07 | Dashboards analíticos | Fase 2. |
| WON'T-08 | Traducción a otros idiomas | Solo español latinoamericano. |
| WON'T-09 | App móvil nativa | Solo web responsive. |
| WON'T-10 | Validación de DNI contra RENIEC/SUNAT | Solo formato. |
| WON'T-11 | OAuth2 / SSO | Fuera de alcance v1. |
| WON'T-12 | WebAuthn / 2FA | Fase 2. |