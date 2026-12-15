# Backlog de tareas

## Convención

- ID: T-NNN (numeración estable, no se reutiliza).
- Origen: RF/RNF/US/INV/ADR que motiva la tarea.
- Iteración: en qué iteración TDD se ejecuta.
- Estado: pending | in_progress | done | blocked | wontfix.
- Dependencias: IDs de otras tareas o "—".

## Progreso global

| Iteración | Total | Done | Pending | Blocked |
|---|---|---|---|---|
| 1 | 10 | 10 | 0 | 0 |
| 2 | 9 | 9 | 0 | 0 |
| 3 | 7 | 7 | 0 | 0 |
| 4 | 7 | 7 | 0 | 0 |
| 5 | 8 | 8 | 0 | 0 |
| 6 | 9 | 9 | 0 | 0 |
| 7 | 6 | 6 | 0 | 0 |
| 8 | 20 | 20 | 0 | 0 |
| 8.5 | 12 | 12 | 0 | 0 |
| 9 | 5 | 5 | 0 | 0 |
| 10 | 8 | 8 | 0 | 0 |
| 11 | 5 | 5 | 0 | 0 |
| 12 | 4 | 4 | 0 | 0 |
| 13 | 3 | 3 | 0 | 0 |
| 14 | 4 | 4 | 0 | 0 |
| 15 | 2 | 2 | 0 | 0 |
| 16 | 2 | 2 | 0 | 0 |
| 17 | 2 | 2 | 0 | 0 |
| 18 | 2 | 2 | 0 | 0 |
| 19 | 4 | 4 | 0 | 0 |
| 20 | 3 | 3 | 0 | 0 |
| 21 | 2 | 2 | 0 | 0 |
| 22 | 2 | 2 | 0 | 0 |
| 23 | 3 | 3 | 0 | 0 |
| 24 | 2 | 2 | 0 | 0 |
| 25 | 3 | 3 | 0 | 0 |
| 26 | 2 | 2 | 0 | 0 |
| 27 | 4 | 4 | 0 | 0 |
| 28 | 1 | 1 | 0 | 0 |
| 29 | 18 | 18 | 0 | 0 |
| 30 | 4 | 4 | 0 | 0 |
| 31 | 4 | 4 | 0 | 0 |
| 34 | 2 | 2 | 0 | 0 |
| 35 | 9 | 7 | 2 | 0 |
| 48 | 24 | 22 | 0 | 2 |
| Post-MVP | 13 | 13 | 0 | 0 |
| Total | 225 | 221 | 2 | 2 |

> Nota: `in_progress` se cuenta en `Pending`. Al cierre de cada iteración se
> actualiza esta tabla y se commitea junto con el código.

## Iteración 1 — Modelos Django + constraints + triggers (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-001 | `apps/domain/exceptions.py` (DomainError) + `base.py` (UUIDModel, TimeStampedModel, RatioField) | ADR-013 | done | — |
| T-002 | `enums.py` (8 TextChoices) | ADR-001 | done | — |
| T-003 | Modelos Person, CertificateType, FieldDefinition | INV-05, RF-01, RF-02 | done | T-001, T-002 |
| T-004 | Modelos Enrollment, EnrollmentBatch, PersonEnrollment | RF-03, RF-04, INV-04 | done | T-001, T-002 |
| T-005 | Modelos Template, TemplateVersion (+publish) | RF-08, INV-01 | done | T-001 |
| T-006 | Modelos FieldPlacement, ParagraphFormat (bounds/coherencia/inmutabilidad) | INV-03, INV-09 | done | T-003, T-005 |
| T-007 | Modelos Asset, ImagePlacement | RF-06 | done | T-005 |
| T-008 | Modelos Certificate, VerificationToken, CertificateRevocation, AuditLog | INV-06, INV-07, RF-14 | done | T-004, T-005 |
| T-009 | Migraciones 0001_initial + 0002_invariants_triggers | INV-01, INV-03, INV-04, INV-05, INV-09 | done | T-003..T-008 |
| T-010 | `tests/integration/test_db_enforcement.py` (SQL crudo) | INV-01, INV-03, INV-09 | done | T-009 |

## Iteración 2 — Métodos de dominio (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-020 | Registry + puertos de repositorio | ADR-013 | done | — |
| T-021 | Repos Django + wiring en ready() | ADR-013 | done | T-020 |
| T-022 | `PersonResolver.resolve()` | INV-05, RF-04 | done | T-020, T-021 |
| T-023 | `generate_token()` puro | INV-07, RF-10 | done | — |
| T-024 | `SnapshotBuilder.build()` | INV-08, RF-09 | done | — |
| T-025 | Tests unitarios de SnapshotBuilder | INV-08 | done | T-024 |
| T-026 | Tests unitarios de generate_token | INV-07 | done | T-023 |
| T-027 | `IssuanceService.issue()` mínimo | INV-06, RF-09 | done | T-020..T-026 |
| T-028 | Puerto `UnitOfWork` (atomicidad sin importar Django) | ADR-013 | done | T-020 |

## Iteración 3 — ExcelIngestionService (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-030 | `ExcelIngestionService.ingest()` | RF-04, INV-04, INV-05 | done | T-027 |
| T-031 | Idempotencia por SHA-256 | RF-04, RN-04.1 | done | T-030 |
| T-032 | Validación de fila contra FieldDefinitions | RF-04, RN-04.2 | done | T-030 |
| T-033 | Reporte de ingesta (ok/error/skipped rows) | RF-04 | done | T-030 |
| T-034 | Endpoint POST /enrollments/{id}/upload | RF-04 | done | T-030 |
| T-035 | Migración 0003 person nullable + ADR-014 | US-01, ADR-014 | done | T-009 |
| T-036 | Índice único parcial PersonEnrollment + ADR-015 | INV-04, ADR-015 | done | T-009 |

## Iteración 4 — TemplateVersionService + PlacementValidator (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-040 | `PlacementValidator` (puro) + tests unitarios | ADR-013, INV-03, INV-09 | done | T-006 |
| T-041 | `TemplateVersionService.publish()` + tests | RF-08, INV-01 | done | T-040 |
| T-042 | `TemplateVersionService.clone_version()` + tests | RF-06, RN-06.3 | done | T-041 |
| T-043 | Endpoints de templates y versions | RF-06, RF-08 | done | T-041 |
| T-044 | Test de concurrencia (slow/flaky) | INV-01, ADR-007 | done | T-041 |
| T-045 | Tests de AuditLog (publish/clone) | RF-14 | done | T-041, T-042 |
| T-046 | Activar concurrencia en CI dedicado | INV-01 | done | T-044 |

## Iteración 5 — Rendering + QR (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-050 | RenderingService con ReportLab + renderers + formatter | RF-09, RNF-03, ADR-005 | done | — |
| T-051 | OverlayComposer con pypdf | RF-09, ADR-005 | done | T-050 |
| T-052 | QrGenerator (imagen QR) | RF-10, INV-07 | done | — |
| T-053 | Inyección de QR con pypdf | RF-09, RN-09.5 | done | T-050, T-052 |
| T-054 | IssuanceService completo (con render) | RF-09 | done | T-050..T-053 |
| T-055 | Tests de determinismo (RNF-03) + golden hash | RNF-03 | done | T-050 |
| T-056 | StorageAdapter (puerto) + LocalFilesystemStorage | ADR-006, RNF-34 | done | — |
| T-057 | `AssetKind.QR` + migración 0005 + ADR-016 | RF-10, RN-10.3 | done | — |

## Iteración 6 — Endpoints de administración (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-060 | Auth JWT (login, refresh, logout, me) con cookies httpOnly + axes | RF-19, ADR-009, ADR-010, RNF-30 | done | — |
| T-061 | Endpoints certificate-types + fields | RF-01, RF-02 | done | T-060 |
| T-062 | Endpoints enrollments (upload, mark-ready, issue, person-enrollments) | RF-03, RF-04, RF-05, RF-09 | done | T-060 |
| T-063 | Endpoints templates/versions/placements/publish/preview | RF-06, RF-08 | done | T-060 |
| T-064 | Endpoints issuance (`issue_batch`) | RF-09 | done | T-060 |
| T-065 | Endpoints certificates (download, revoke) | RF-13, RF-15 | done | T-060 |
| T-066 | Exception handler RFC 7807 + paginación | RF-14, RNF-35 | done | T-060 |
| T-067 | Endpoint audit-logs + validación OpenAPI (`schema-validate`) | RF-14, RF-17 | done | T-060 |
| T-068 | `RevocationService` + `EnrollmentService.mark_ready` + `TemplateVersionService.create_version/preview` | RF-05, RF-06, RF-13 | done | — |

## Iteración 7 — Verificación pública (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-070 | `VerificationService.by_dni()` | RF-11 | done | — |
| T-071 | `VerificationService.by_token()` | RF-12 | done | — |
| T-072 | Endpoint /public/verify (DNI) | RF-11 | done | T-070 |
| T-073 | Endpoint /public/verify/{token} | RF-12 | done | T-071 |
| T-074 | Rate limiting (IP + DNI) | RF-20, ADR-011 | done | T-072, T-073 |
| T-075 | Tests de privacidad (RNF-06) | RNF-06 | done | T-072, T-073 |

## Iteración 8 — Frontend (pendiente)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-080 | Setup Next.js + shadcn + Tailwind | — | done | — |
| T-081 | Página login + auth context | RF-19 | done | T-080, T-060 |
| T-082 | Página CRUD certificate-types | RF-01 | done | T-080 |
| T-083 | Página upload Excel | RF-04 | done | T-080, T-034 |
| T-084 | Editor de plantillas (react-konva) | RF-06 | done | T-080, T-043 |
| T-085 | Página emisión | RF-09 | done | T-080, T-064 |
| T-086 | Página verificación pública (DNI) | RF-11 | done | T-080, T-072 |
| T-087 | Página verificación pública (QR) | RF-12 | done | T-080, T-073 |
| T-088 | Deploy: `SECURE_PROXY_SSL_HEADER` + `USE_X_FORWARDED_HOST` para el proxy same-origin (ADR-017) | ADR-017, RNF-30 | done | T-080 |
| T-089 | Página admin: plantillas (lista + crear) | RF-06 | done | T-080 |
| T-090 | Página admin: promociones (lista + detalle) | RF-03, RF-04 | done | T-080 |
| T-091 | Página admin: certificados (lista + detalle + revoke + download) | RF-13, RF-15 | done | T-080 |
| T-092 | Página admin: auditoría (lista + filtros) | RF-14 | done | T-080 |
| T-093 | Contrato OpenAPI: paginación de `/templates` + `GET /certificates` | RF-06, RF-13 | done | T-060 |
| T-094 | Arreglar `make api-diff`: fijar versión de oasdiff + `--strip-prefix-revision` + documentar uso | — | done | — |
| T-095 | Auditar endpoints del backend vs contrato (autogenerados) y decidir cuáles deben existir | — | done | T-093 |
| T-096 | Servir assets de imagen (firma, sello, logo) en el editor | RF-06 | done | T-089 |
| T-097 | BD de test dedicada para E2E (evitar flakiness por datos acumulados) | — | done | — |
| T-098 | Gestión de assets de imagen en el editor (subir/seleccionar firma, sello, logo). Complementa T-096 (servir) | RF-06 | done | T-096 |
| T-099 | Exponer `errors_csv_url` / descarga CSV de errores de ingesta (`IngestionReport`) | RF-04 | done | T-034 |

## Iteración 8.5 — Nuevos requisitos (R4, R5, R7, R1, R2, R3)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-100 | SDD: RF/RNF/US/INV/ADR/OpenAPI/backlog de los nuevos requisitos | — | done | — |
| T-101 | UUID v7: `uuid-utils` + `UUIDModel` default + migración + tests | RNF-38, ADR-018 | done | T-100 |
| T-102 | Código autogenerado `CT-{YYYY}-{NNNN}` (`CertificateTypeSequence` + `SELECT FOR UPDATE`) | RF-01, INV-11, ADR-019 | done | T-100 |
| T-103 | API/contrato: `CertificateTypeWrite` sin `code`, `Read` con `code`; regenerar `types.d.ts` | RF-01, ADR-019 | done | T-102 |
| T-104 | Home pública con buscador + `/verify` → 301 a `/` + footer (layout público) | RF-23, US-05, US-06 | done | T-100 |
| T-105 | Logo en panel admin (placeholder Lucide `graduation-cap` / `NEXT_PUBLIC_LOGO_URL`) | — | done | T-100 |
| T-106 | `PdfViewerDialog` (modal con pdfjs: zoom, páginas, descargar, Esc) | RNF-42 | done | T-100 |
| T-107 | Editor: snap a grid (toggle 1%/2%/5%) | US-02 | done | T-084 |
| T-108 | Editor: alineación a página (6 posiciones) | US-02 | done | T-084 |
| T-109 | Editor: duplicar (`Ctrl+D`, offset +0.02) | US-02 | done | T-084 |
| T-110 | Editor: capas (frente/fondo por `z_index`) | US-02 | done | T-084 |
| T-111 | Editor: undo/redo (`Ctrl+Z` / `Ctrl+Shift+Z`, pila en memoria) | US-02 | done | T-084 |

## Iteración 9 — Envío por email (R6)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-112 | `EmailSettings` singleton cifrado (Fernet) + endpoints `GET/PUT /email-settings`, `POST /email-settings/test` | RF-22, RNF-40, INV-12, ADR-021 | done | T-100 |
| T-113 | `EmailSender` (puerto) + `SmtpEmailSender` + `SendCertificatesService` + rate limit + `EmailLog`/`AuditLog` | RF-22, RNF-39, RNF-41, INV-10, ADR-020 | done | T-112 |
| T-114 | Frontend `EmailSettingsForm` (config SMTP en admin) | RF-22 | done | T-112 |
| T-115 | Frontend `SendEmailsButton` + vista `EmailLog` | RF-22 | done | T-113 |
| T-116 | E2E + i18n + cierre Iteración 9 | RF-22, US-10 | done | T-113, T-115 |
| T-121 | Envío de prueba y envío de certificados usan las credenciales SMTP guardadas (RN-22.11), no la configuración global de Django (Mailhog) | RF-22, RN-22.11, RNF-40 | done | T-112, T-113 |

## Iteración 10 — Corrección de bugs del editor y endurecimiento (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-130 | Editor: corregir error de sintaxis en `pdf-canvas.tsx` que rompía el lienzo (bloqueaba formato en vivo, QR y objetos) | RF-06, US-02 | done | T-124 |
| T-131 | Editor: previsualizar `ParagraphFormat` en vivo (tamaño, color, alineación, valign, negrita/cursiva/subrayado, mayúsculas, prefijo/sufijo) | RF-07, RN-07.5, US-02 | done | T-119 |
| T-132 | Editor: re-alta de un `FieldDefinition` tras eliminar su placement y guardar (regresión INV-09) | RF-06, RN-06.8, INV-09 | done | T-084 |
| T-133 | Editor: "Agregar QR" idempotente (no duplica; selecciona el existente) y render del asset QR en el lienzo | RF-10, RN-10.6, US-02 | done | T-129 |
| T-134 | `IssuanceService.issue_batch` dentro de una única transacción atómica (incluye `SELECT ... FOR UPDATE`) | RF-09, RN-09.7 | done | T-064 |
| T-135 | Empaquetar `data_snapshot.schema.json` en `apps/application/issuance/schemas/` (emisión sin depender de `docs/`) | RF-09, RN-09.8, INV-08 | done | T-024 |
| T-136 | Revocación concurrente: traducir `IntegrityError` del `OneToOne` a `already_revoked` (409, no 500) | RF-13, RN-13.4 | done | T-068 |
| T-137 | Actualizar trazabilidad (matriz + iteraciones) y specs con las reglas nuevas | — | done | T-130..T-136 |

## Iteración 11 — Verificación por QR y descarga pública (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-138 | Corregir `PUBLIC_BASE_URL` para que el QR/enlaces de email apunten al frontend (`/verify/{token}`), no al API | RF-10, RF-12, RN-12.6 | done | T-100 |
| T-139 | Endpoint público de descarga `GET /api/v1/public/certificates/{token}/download` + `VerificationService.document_by_token` | RF-15, RN-15.3, RN-15.4 | done | T-073 |
| T-140 | Contrato OpenAPI del endpoint público + regenerar `types.d.ts` | RF-15 | done | T-139 |
| T-141 | Frontend: botones "Ver certificado" (modal `PdfViewerDialog`) y "Descargar certificado" en la verificación por token | RF-15, RN-15.5, US-06 | done | T-087 |
| T-142 | Tests backend (descarga pública por token) y frontend (`TokenVerification`) + trazabilidad | RF-15 | done | T-139, T-141 |

## Iteración 12 — Búsqueda pública profesional (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-143 | API pública: incluir `certificate_code` (no PII) en la búsqueda por DNI | RF-11, RN-11.6 | done | T-070 |
| T-144 | Componente reutilizable `CertificateActions` (Ver en modal + Descargar) por token | RF-15, US-05 | done | T-141 |
| T-145 | Rediseño profesional de la home: hero institucional, tarjeta de búsqueda, tabla accesible (desktop) + tarjetas (móvil), estados claros | RF-11, RN-11.7, US-05 | done | T-104 |
| T-146 | i18n, tests (HomeSearch/TokenVerification) y trazabilidad de la búsqueda | RF-11, RF-15 | done | T-143, T-145 |

## Iteración 13 — Filtros y exportación de la búsqueda pública (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-147 | Filtros client-side por estado y tipo de certificado + helper puro `filterCertificates`/`uniqueTypes` | RF-11, RN-11.8, US-05 | done | T-145 |
| T-148 | Exportación CSV (UTF-8, escape) de los resultados filtrados + helper `toCsv`/`downloadCsv` | RF-11, RN-11.9, US-05 | done | T-145 |
| T-149 | i18n, tests (HomeSearch, `csv`, `certificates`), trazabilidad de la iteración | RF-11 | done | T-147, T-148 |

## Iteración 14 — Paginación configurable e interfaz adaptable (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-150 | `Pagination` con selector de tamaño (5/10/15/20/100) y layout responsive | RNF-44, RF-11 | done | T-122 |
| T-151 | Paginación client-side en la búsqueda pública (default 10), reinicio al filtrar/cambiar tamaño | RF-11, RN-11.10, US-05 | done | T-147 |
| T-152 | Estandarizar paginación (tamaño + `page_size` al API) en las tablas de admin | RNF-44, RF-11 | done | T-150 |
| T-153 | RNF-44 (interfaz adaptable) + tests (`pagination`, `HomeSearch`) + trazabilidad | RNF-44 | done | T-150..T-152 |

## Iteración 15 — Defaults de paginación (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-154 | Default de paginación: **10** filas en tablas admin y API (`StandardPagination.page_size`/`PAGE_SIZE`); **5** en la búsqueda pública de certificados | RF-11, RNF-44, RN-11.10 | done | T-150, T-151 |
| T-155 | Actualizar tests (backend `page_size`=10, frontend default 5) y trazabilidad | RF-11, RNF-44 | done | T-154 |

## Iteración 16 — Iconos en la barra de menú del admin (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-156 | Iconos (lucide) en cada ítem de la navegación del admin + icono en "Cerrar sesión"; decorativos (`aria-hidden`) para no duplicar el texto accesible | RNF-12, RNF-17 | done | T-080 |
| T-157 | Test de `AdminShell` (un `svg` por ítem) + trazabilidad | RNF-12 | done | T-156 |

## Iteración 17 — Lienzo del editor con estilo Canva (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-158 | Contraste del área de trabajo y sombra de la hoja en el editor (efecto "papel flotante", centrado) | RF-06, RN-06.9, US-02 | done | T-124 |
| T-159 | Tests (`pdf-canvas` sombra; página del editor fondo contrastado) + trazabilidad | RF-06, RN-06.9 | done | T-158 |

## Iteración 18 — Vista previa con el fondo de la plantilla (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-160 | Vista previa conserva el PDF subido como fondo: `RenderingService.render(with_background=...)` y `preview()` con degradación si el fondo no está disponible | RF-18, RN-18.1, US-02 | done | T-041 |
| T-161 | Tests (`preview_includes_uploaded_background`, `render_with_background_overlays_base_pdf`) + trazabilidad | RF-18 | done | T-160 |

## Iteración 19 — Versión vigente explícita y rollback (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-162 | `CertificateType.active_version` (FK nullable) + migración; `get_published_for_certificate_type` prioriza la vigente (fallback a mayor número) | RF-08, RN-08.4/5 | done | T-009 |
| T-163 | `TemplateVersionService.publish` activa automáticamente; nuevo `activate()` (rollback) y endpoint `POST /template-versions/{id}/activate`; `is_active` en el serializer; mapeo `version_not_published` | RF-08, RN-08.4/5, US-03 | done | T-162 |
| T-164 | Frontend: badge "Vigente" y botón "Usar esta versión" (rollback, sin duplicar) en la lista de versiones | RF-08, US-03 | done | T-163 |
| T-165 | Tests (servicio, emisión usa la vigente, API, frontend) + trazabilidad + contrato/tipos | RF-08 | done | T-163, T-164 |

## Iteración 20 — Agregar personas después de emitir (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-166 | Permitir alta unitaria y carga Excel en `draft`/`ready`/`issued` (bloquear `issuing`/`archived`) → `enrollment_not_editable` (409) | RF-03, RF-04, RN-04.8/11 | done | T-126 |
| T-167 | Frontend: habilitar "Marcar como lista" cuando `issued` (emitir solo los nuevos pendientes con la versión vigente) | RF-05, RF-09, US-01 | done | T-166 |
| T-168 | Tests (participantes draft/ready/issued, Excel bloqueado en issuing, IssuePanel) + spec/trazabilidad | RF-03, RF-04, RF-05 | done | T-166, T-167 |

## Iteración 21 — El certificado conserva el fondo de la plantilla (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-169 | La emisión conserva el PDF de plantilla como fondo (overlay) aunque `pdf_presigned=false`, con degradación si no es recuperable | RF-09, RN-09.9, ADR-005 (enmienda) | done | T-054 |
| T-170 | Test `test_issue_keeps_template_background` + spec/ADR/trazabilidad | RF-09 | done | T-169 |

## Iteración 22 — Consistencia: regenerar PDFs de certificados existentes (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-171 | `IssuanceService.rerender` (reconstruye desde `data_snapshot` + versión, con fondo, reusa token) + comando `manage.py rerender_certificates` | RF-09, RN-09.10 | done | T-169 |
| T-172 | Test `test_rerender_rebuilds_pdf_with_background` + spec/trazabilidad + ejecución en dev | RF-09 | done | T-171 |

## Iteración 23 — Información relevante en el panel admin (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-173 | Serializers admin con datos útiles: `PersonEnrollment` (full_name/dni/email), `Certificate` (certificate_type_name/certificate_code/full_name), `Enrollment` (certificate_type_name) + select_related | RF-03, RF-13, RN-03.5/13.5 | done | T-090 |
| T-174 | Frontend: inscripciones (nombre+DNI), certificados (titular/tipo/código), promociones (tipo) en lugar de UUIDs | RF-03, RF-13 | done | T-173 |
| T-175 | Tests + contrato OpenAPI/tipos + trazabilidad | RF-03, RF-13 | done | T-173, T-174 |

## Iteración 24 — El panel de Recursos no lista el QR (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-176 | Filtrar los assets `kind="qr"` del panel Recursos (se agregan con el botón dedicado) | RF-10, RN-10.7 | done | T-133 |
| T-177 | Test `AssetPalette` (no lista QR) + trazabilidad | RF-10 | done | T-176 |

## Iteración 25 — Corregir datos y reintentar emisión (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-178 | `PATCH /persons/{id}` (corregir nombre/DNI/email) + `ParticipantService.update_person` + auditoría + `dni_already_exists` (409) | RF-03, RN-03.6, INV-05 | done | T-127 |
| T-179 | Reintento de emisión fallida (RF-16): `POST /enrollments/{id}/person-enrollments/{pe_id}/retry` (error → pending) + `participant_not_error` (409) | RF-16 | done | T-064 |
| T-180 | Frontend: acciones "Editar datos" (diálogo) y "Reintentar" en el detalle de la promoción + contrato/tipos | RF-03, RF-16 | done | T-178, T-179 |

## Iteración 26 — Confirmaciones en acciones irreversibles (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-181 | `IssuePanel`: confirmación (modal) antes de "Marcar como lista" y "Emitir certificados" | RF-05, RF-09, RN-05.3/09.11 | done | T-085 |
| T-182 | Tests `IssuePanel` (confirmar/emitir) + spec/trazabilidad | RF-05, RF-09 | done | T-181 |

## Iteración 27 — Editar promoción, participante, campo y plantilla (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-183 | Editar promoción: `PATCH /enrollments/{id}` (nombre siempre; `issue_date` solo pre-emisión) + UI | RF-03, RN-03.7 | done | T-178 |
| T-184 | Editar `row_data` del participante: `PATCH .../person-enrollments/{pe_id}` + exponer `row_data` + UI dinámica | RF-04, RN-04.12 | done | T-180 |
| T-185 | Editar/eliminar `FieldDefinition`: `PATCH`/`DELETE /certificate-types/{id}/fields/{field_id}` (bloqueo si tiene placements) + UI | RF-02, RN-02.5 | done | T-128 |
| T-186 | Editar plantilla: `PATCH /templates/{id}` (nombre/activo) + UI | RF-06, RN-06.10 | done | T-089 |

## Iteración 28 — Breadcrumb en dashboard admin (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-187 | Dashboard admin: reemplazar `<h1>`/`<p>` manual por `PageHeader` (con breadcrumb = "Administración") + test | RNF-12 | done | — |

## Iteración 29 — Tema visual configurable (branding) (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-188 | Backend: `ThemeSettings` singleton (model + serializers + vistas) | RF-24, INV-13 | done | — |
| T-189 | Backend: tests del modelo y endpoints (`test_theme_settings.py`) | RF-24, INV-13 | done | T-188 |
| T-190 | Backend: migración de BD para `ThemeSettings` | RF-24, INV-13 | done | T-188 |
| T-191 | Backend: registrar URLs (`theme-settings`, `public/theme-settings`, `public/theme-settings/logo`) | RF-24, INV-13 | done | T-188 |
| T-192 | Frontend: `lib/theme/contrast.ts` (WCAG luminancia + foreground color) + tests | INV-13 | done | — |
| T-193 | Frontend: `lib/api/resources/theme.ts` (API resource helpers: getThemeSettings, updateThemeSettings, getPublicThemeSettings) | RF-24 | done | — |
| T-194 | Frontend: `app/layout.tsx` (SSR theme injection con timeout + fallback) | RF-24, INV-13 | done | T-192, T-193 |
| T-195 | Frontend: componente `BrandingSettingsForm` (color picker + preview en vivo) | RF-24, US-11 | done | T-192, T-193 |
| T-196 | Frontend: hub `/admin/settings/page.tsx` (cards a Email + Branding) | RF-24, US-11 | done | — |
| T-197 | Frontend: página `/admin/settings/branding/page.tsx` + formulario de branding | RF-24, US-11 | done | T-195, T-196 |
| T-198 | Frontend: actualizar `/admin/settings/email/page.tsx` con breadcrumbs consistentes | RF-24 | done | T-196 |
| T-199 | Frontend: cambiar sidebar de `/admin/settings/email` → `/admin/settings` (hub único) | RF-24, US-11 | done | T-196 |
| T-200 | Frontend: actualizar `admin-shell.tsx` para usar logo dinámico del tema (fallback a `NEXT_PUBLIC_LOGO_URL`) | RF-24 | done | T-193 |
| T-201 | Frontend: actualizar `home-search.tsx` para usar logo dinámico del tema | RF-24 | done | T-193 |
| T-202 | Frontend: agregar tokens `--success` y `--success-foreground` a `globals.css` (refactor de hardcodeados) | RF-24, INV-13 | done | — |
| T-203 | Frontend: mensajes i18n para admin.settings y admin.settings.branding | RF-24 | done | — |
| T-204 | Frontend: tests para `layout.tsx` (fetch exitoso + fallback) | RF-24 | done | T-194 |
| T-205 | Frontend: tests para `BrandingSettingsForm` (renderizado + flujo básico) | RF-24, US-11 | done | T-195 |

## Iteración 30 — Sidebar admin responsive en móvil (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-206 | Frontend: crear `admin-nav.tsx` (componente reutilizable de navegación) | RNF-44 | done | — |
| T-207 | Frontend: crear `components/ui/sheet.tsx` (drawer posicionado a la izquierda) | RNF-44 | done | — |
| T-208 | Frontend: actualizar `admin-shell.tsx` con botón hamburguesa (Menu icon) + drawer móvil (md:hidden) | RNF-44 | done | T-206, T-207 |
| T-209 | Frontend: tests para `AdminShell` (hamburguesa abre drawer, 7 items navegación, closes on navigate) | RNF-44 | done | T-206, T-208 |
| T-210 | Frontend: footer profesional de la página de búsqueda pública (RN-23.7–23.9): landmark `contentinfo`, bloque de identidad, navegación secundaria, año dinámico, layout responsivo | RF-23 | done | T-209 |
| T-211 | Frontend: tarjeta de búsqueda pública por encima del hero (`relative z-10`, RN-23.10) + tests `HomeSearch` | RF-23 | done | T-210 |

## Iteración 31 — Rediseño visual de verificación pública (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-210 | Frontend: actualizar `components/ui/badge.tsx` para usar tokens `--success` / `--success-foreground` | RF-24, INV-13 | done | T-202 (iter 29) |
| T-211 | Frontend: agregar enlace "Volver al inicio" en `token-verification.tsx` + pulir jerarquía visual | US-11 | done | T-210 |
| T-212 | Frontend: cambiar icono `ShieldCheck` en verificación de `text-green-600` → `text-success` | RF-24, INV-13 | done | T-210 |
| T-213 | Frontend: tests para `TokenVerification` (enlace "Volver al inicio", badge success, color del icono) | US-11 | done | T-211 |

## Iteración 34 — Wiki LLM de la aplicación (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-214 | Documentación: RNF-45 en la spec, matriz de trazabilidad y test de integridad de la wiki (`backend/tests/unit/test_llm_wiki.py` y `frontend/tests/unit/wiki/routes.test.ts`, rojo primero) | RNF-45, AGENTS.md | done | — |
| T-215 | Documentación: wiki navegable `docs/wiki/` (esquema `CLAUDE.md`, índice, log, fuentes, conceptos, entidades y síntesis) que cubre la aplicación completa sin necesidad de leer el código | RNF-45 | done | T-214 |

## Iteración 35 — Identidad institucional y envío de correos por promoción (parcial)

Origen: solución ganadora del arena (`.arena/run-20261009-184808-s68185/r4/r4-m01.a003.solution.md`). IDs renumerados desde T-216 porque T-210 a T-213 ya existen.

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-216 | Spec RF-25 (RN-25.1 a RN-25.11) y ADR-025 (identidad institucional en base de datos) | RF-25, ADR-025 | done | — |
| T-217 | Backend: dominio `apps/domain/institution/identity.py` (validación, render del correo, `pdf_metadata`) con pruebas rojas | RF-25 | done | T-216 |
| T-218 | Backend: singleton `InstitutionSettings` + migración `0014` + repositorio | RF-25 | done | T-217 |
| T-219 | Backend: API `GET/PUT /institution-settings` y `GET /public/institution-settings` | RF-25 | done | T-218 |
| T-220 | Backend: metadatos del PDF parametrizados (composers, `inject_qr`, emisión) | RF-25, RNF-03 | done | T-218 |
| T-221 | Backend: `EmailSendingService` usa asunto y cuerpo configurados; `from_name` en `From` | RF-25, RF-22 | done | T-218 |
| T-222 | Frontend: `/admin/settings/institution` (identidad visual y textos), nombre público en pie y título, enlace en la barra lateral | RF-25, RN-25.19, RN-25.20 | done | T-219 |
| T-223 | Corrección del envío de correo por promoción: botón montado, cuota por ventana, PDF obligatorio, 429 con resultado parcial, `Retry-After` por ventana, `force` por esquema, auditoría de cambio de correo | RF-22, RF-03 | done | — |
| T-224 | Aviso visible de cambio de correo en la importación de Excel (`email_changes` en la respuesta de carga, mismo hecho auditado como `person_email_updated`) | RF-04, RN-04.12 | done | T-223 |
| T-255 | Corregir las consultas del servidor de Next (tema y nombre): usaban una ruta relativa y siempre caían al valor por defecto | RF-24, RF-25, RN-25.21 | done | T-222 |
| T-256 | Guardar cambios de giro, "solo si no está presellado", imagen o campo aunque sean la única modificación del placement | RF-06, RN-06.14 | done | — |
| T-257 | Clave del throttle por DNI con HMAC y duración mínima de las respuestas públicas (`PUBLIC_MIN_RESPONSE_MS`) | RF-11, RF-12, RN-11.3, RN-11.5, RN-12.5 | done | — |
| T-258 | CSP estricta con nonce por petición en las páginas de Next | RNF-35 | done | — |
| T-259 | E2E ejecutables bajo base path (`PLAYWRIGHT_BASE_URL`), guardia de CSP y E2E de emisión; pruebas desactualizadas corregidas | RF-09, RNF-35 | done | T-258 |
| T-260 | La pantalla de emisión desmontaba el panel en cada sondeo (sin aviso de detenida ni de éxito) | RF-09, RN-09.15, RN-09.17 | done | T-259 |
| T-261 | Declarar INV-13, US-11 y US-12; auditoría inmutable por trigger (INV-14, migración 0018); wiki al día | INV-13, INV-14, RF-14 | done | — |
| T-262 | Carga de 1.000 filas y benchmark con 1, 2 y 4 workers (`backend/scripts/bench_issuance.py`) | RNF-01, RNF-15 | done | T-259 |
| T-263 | Sesión de 12 h con access de 30 min, revocación por sesión al salir, detección de reuso y renovación automática en el panel (migración 0019) | RF-19, RN-19.1..RN-19.11 | done | — |
| T-264 | Instalación manual con imágenes precompiladas: `deploy/instalar.sh` (secretos, arranque, administrador y publicación en el nginx existente con restauración) | RNF-35, ADR-017 | done | T-263 |

## Iteración 48 — Orden de emisión firmada con DNIe (RF-26)

Origen: pedido del usuario con fotos del lector (`foto lectora/`): lector PC/SC genérico, DNI electrónico 3.0 y ReFirma PDF 1.6. Decisión del 2026-12-13: una sola firma sobre una orden de emisión (no firmar ni subir cada certificado); conviven el sello visual y la orden firmada.

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-265 | Spec RF-26, RNF-46, INV-15, INV-16, US-13/UC-11 y ADR-027; retirar WON'T-03 y WON'T-04; reescrita como orden de emisión firmada | RF-26, ADR-027 | done | — |
| T-266 | Prueba de concepto manual con el lector real: lector, tarjeta, ReFirma PDF 1.6, PDF firmado y lote de 3 analizados; PIN una vez por archivo (ver ADR-027) | ADR-027 | done | T-265 |
| T-267 | Dominio de firma (`apps/domain/signing/rules.py`): estados, tope de 1 a 4 firmas, orden y repetidos, autorización, validez del certificado, perfil aceptado, hora de firma y campos públicos | INV-15, INV-16, RN-26.6, RN-26.8, RN-26.16..RN-26.19 | done | T-266 |
| T-279 | Ajustar el dominio a la orden: renombrar `certificate_already_signed` a `order_already_authorized` y documentar que las reglas se aplican a la orden (pruebas rojas primero) | INV-15, RN-26.19 | done | T-267 |
| T-268 | Dominio: árbol de Merkle (raíz, prueba y verificación) y hoja canónica con sal (`test_merkle_tree.py` primero) | RN-26.4, INV-15 | done | T-267 |
| T-269 | Persistencia: `Signer` (DNI único, huella), `IssuanceOrder` (sal, `data_root`, firmas requeridas, cargos, anulada), `OrderSignature`, campos `order_*` en `Certificate`, `signed_order_required` en `InstitutionSettings`; migración y repositorios | INV-16, RN-26.1, RN-26.8, RN-26.19 | done | T-267 |
| T-270 | PDF de la orden: render determinista de una hoja con los datos de RN-26.3 | RN-26.3 | done | T-268 |
| T-271 | Verificador de firma PAdES de la orden (solo verifica, no firma): `ByteRange`, resumen, perfil y prefijo exacto de la versión anterior | RN-26.5, RN-26.7, RN-26.25 | done | T-267 |
| T-272 | Validador del certificado del firmante: cadena hasta raíces configuradas, vigencia, `nonRepudiation`, revocación por CRL/OCSP (parcial: ver T-282) | RN-26.6, RN-26.27 | done | T-267 |
| T-282 | Importar la TSL XML de INDECOPI verificando su firma y vigencia (`trust_list_unavailable`), con caché y reintento de OCSP/CRL, y guardar resultado y hora de consulta con la firma | RN-26.24, RN-26.27 | done | T-272 |
| T-283 | Bloqueo de la promoción (RN-26.9): cambiar participantes, campos o plantilla con orden en espera o autorizada la anula (`void`), con auditoría | RN-26.9, INV-15 | done | T-273 |
| T-284 | Almacenamiento S3/R2 (`S3Storage`, fábrica por `STORAGE_BACKEND`) y la API usa el almacenamiento registrado, no el disco | RNF-14, ADR-006 | done | T-275 |
| T-285 | Frontend para Cloudflare Workers (OpenNext: `open-next.config.ts`, `wrangler.jsonc`, scripts `cf:*`) | RNF-14 | done | T-284 |
| T-286 | Guía de despliegue con Cloudflare (`docs/deploy/cloudflare.md`) y variables en `.env.prod.example` | RNF-14 | done | T-285 |
| T-287 | IP real del cliente y aislamiento del backend tras el Worker (`EDGE_SECRET`, `X-Client-IP`, `/api/v1/health`); matcher del middleware de CSP corregido | RNF-30 | done | T-285 |
| T-288 | Prueba de carga k6 (`load/verify.js`, `make load-test`) y lista de salida a Cloudflare | RNF-08, RNF-14 | done | T-287 |
| T-289 | PlanetScale desde Cloudflare: TLS y pooler por variables, caché en PostgreSQL (`CACHE_BACKEND=database`), guía actualizada | RNF-14 | done | T-286 |
| T-290 | Reemplazar Celery y Redis por Cloudflare Queues | RNF-14, RF-09 | done | T-289 |
| T-273 | `IssuanceOrderService`: crear, importar firma, autorizar y anular; auditoría; idempotente | RN-26.3, RN-26.11..RN-26.13, RN-26.18..RN-26.20 | done | T-269..T-272 |
| T-274 | Emisión condicionada: exige orden autorizada si `signed_order_required`, guarda `order_id`, hoja y prueba, y rechaza `order_data_mismatch` por fila | RN-26.10, INV-15 | done | T-273 |
| T-275 | API: firmantes, órdenes (crear, descargar, subir firma, estado), ajuste `signed_order_required`; OpenAPI | RF-26 | done | T-273 |
| T-276 | Frontend: firmantes, orden de emisión (crear, descargar, subir, "n de N firmas"), ajuste del modo | RN-26.14, RF-26 | done | T-275 |
| T-277 | Verificación pública: orden firmada, firmantes, enlace al PDF firmado y prueba de pertenencia, sin datos sensibles | RN-26.21, RN-26.28, RF-11, RF-12 | done | T-274 |
| T-278 | Guía de uso (firmar la orden con ReFirma) y wiki al día | RF-26, RNF-45 | done | T-276 |
| T-280 | Componente web de Firma Perú para automatizar descarga y subida de la orden | RN-26.22 | blocked | Descartada por decisión del usuario (13-dic-2026): no se usarán credenciales de la PCM |
| T-281 | Agente local con PC/SC para firmar sin herramienta externa | RN-26.22, RNF-46 | blocked | Documentación o SDK de RENIEC para el DNIe 3.0 |

## Iteración 36 — Correo de certificado HTML, sin PDF adjunto (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-225 | Correo de certificado: enlace con botón en HTML, logo y nombre de la entidad como remitente, sin PDF adjunto (RN-22.5 actualizada). El logo solo se incrusta si hay logo subido; el SVG por defecto se muestra como texto | RF-22, RN-22.5, RF-25 | done | T-221, T-216 |

## Iteración 37 — Datos de contacto en el correo y vista previa (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-226 | Campos de contacto en la identidad institucional (correo, teléfono, web, dirección): modelo, migración 0017, validación, API y OpenAPI | RF-25, RN-25.12 | done | T-216 |
| T-227 | Pie del correo de certificado con los datos de contacto no vacíos (envío y plantilla compartida) | RF-22, RF-25, RN-25.13 | done | T-226, T-225 |
| T-228 | Vista previa del correo: `POST /institution-settings/preview` y tarjeta "Vista previa del correo" en Identidad | RF-25, RN-25.14, RN-25.15 | done | T-227 |
| T-229 | Verificación en navegador de la vista previa y registro de trazabilidad | RF-25 | done | T-228 |

## Iteración 38 — Formato del correo y vista previa (cerrada)

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-230 | Parte de texto plano del correo de certificado con el mismo contenido (saludo, enlace, contacto, aviso) | RF-22, RF-25, RN-25.16 | done | T-227 |
| T-231 | Plantilla HTML responsive: datos de contacto etiquetados, preheader y columna única en móvil | RF-22, RF-25, RN-25.17 | done | T-227 |
| T-232 | Vista previa con selector Escritorio/Móvil y altura suficiente para el pie | RF-25, RN-25.18 | done | T-228 |
| T-233 | Verificación en navegador de ambas vistas y registro de trazabilidad | RF-25 | done | T-230..T-232 |

## Iteración 39 — Cola de emisión y caché de verificación (cerrada)

Decisión en ADR-026: Celery (no Kafka) para emitir lotes grandes; caché de
verificación en Redis invalidado solo por cambios del administrador; `ETag`/`304`
en descargas; los PDFs **no** van a Redis.

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-244 | Spec: RN-09.12..RN-09.17, RN-11.11..RN-11.14, RN-12.7, RN-15.6, RN-15.7; ADR-026; ADR-008 actualizado; checklist de `04-performance.md`; wiki (índice de ADR) | RF-09, RF-11, RF-12, RF-15, RNF-02 | done | — |
| T-245 | `ETag`/`304` en descargas pública y de admin, sin leer el storage en `304` | RF-15, RN-15.6 | done | T-244 |
| T-246 | Puerto `verification_cache` + adaptador Redis (clave HMAC, generación, fail-open con `WARNING`) | RF-11, RN-11.11, RN-11.14 | done | T-244 |
| T-247 | `VerificationService` usa el caché en DNI y token; auditoría, throttles, `scan_count` y expiración siguen por request | RF-11, RF-12, RN-11.13, RN-12.7, RNF-25 | done | T-246 |
| T-248 | Invalidación por generación tras commit: emitir, re-renderizar, revocar, editar tipo/plantilla/persona | RF-11, RN-11.12, RF-13 | done | T-246 |
| T-249 | Puerto `issuance_queue` + `IssuanceService` decide sincrónico/asíncrono por `ISSUANCE_ASYNC_THRESHOLD`; procesamiento por fila e idempotente | RF-09, RN-09.12, RN-09.13, RN-09.15, INV-06 | done | T-244 |
| T-250 | Tarea Celery `issue_enrollment_batch` (adaptador delgado, `acks_late`, reintentos con backoff, máx. 3) + `202` en `POST /enrollments/{id}/issue` y OpenAPI | RF-09, RN-09.12, RN-09.14, RN-09.16 | done | T-249 |
| T-251 | UI: "Emisión en curso" con avance y sondeo cada 3 s; botón deshabilitado en `issuing`; "parece detenida" + Reanudar tras 2 min sin avance (cliente, sin migración) | RF-09, RN-09.17 | done | T-250 |
| T-252 | Operación: worker obligatorio en dev (`make up`) y prod; `WEB_CONCURRENCY` y `ISSUANCE_ASYNC_THRESHOLD` en `.env.prod.example`; `docs/deploy/produccion.md` | RNF-15, ADR-026 | done | T-250 |
| T-253 | Verificación de punta a punta en el stack `:prod` y registro de trazabilidad | RF-09, RF-11, RF-15 | done | T-245..T-252 |
| T-254 | Defecto hallado en la verificación E2E: `redis>=5.0,<6` chocaba con `kombu` (exige redis-py ≥ 6.1) y el worker no arrancaba; pin a `redis>=6.1,<7` | RNF-15, ADR-026 | done | T-252 |

## Backlog post-MVP

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-117 | Editor: selección múltiple (Shift+click) | US-02 | done | T-107..T-111 |
| T-118 | Editor: rotación de placements | US-02 | done | T-107..T-111 |
| T-119 | Editor: texto enriquecido (negrita/cursiva/subrayado) | US-02 | done | T-107..T-111 |
| T-120 | Adjuntar el PDF del certificado en el email (hoy solo enlace) | RF-22, RN-22.5 | superseded | T-113 |
| T-121 | Route handler para `/verify` con 301 estricto (hoy `permanentRedirect` = 308) | RF-23, US-05 | done | T-104 |
| T-122 | Configurar umbral de cobertura del frontend (≥75%) en `vitest.config.ts`/CI | RNF-43 | done | T-116 |
| T-123 | Deshabilitar "duplicar" para `FieldPlacement` (INV-09: field único por versión); habilitar solo para `ImagePlacement` | US-02, INV-09 | done | T-109 |
| T-124 | Editor estilo Konva Canvas Editor: cámara de `Stage` (zoom real), snapping entre objetos y panel de objetos accesible | US-02 | done | T-117 |
| T-125 | Alta de promoción desde la UI (`/admin/enrollments/new` + botón en la lista) | RF-03 | done | T-090 |
| T-126 | Descarga de plantilla XLSX de participantes y alta unitaria de participante (endpoint + UI) | RF-03, RF-04 | done | T-083 |
| T-127 | Alta de asistente en modal desde el detalle de la promoción + descarga de plantilla en el detalle | RF-03 | done | T-126 |
| T-128 | UI de gestión de `FieldDefinition` por tipo (crear/listar + "campos base") | RF-02 | done | T-082 |
| T-129 | Asset QR singleton (`POST /assets/qr`) + botón "Agregar QR" en el editor | RF-10 | done | T-096 |

## Orden de fases (secuenciación)

- **Iteración 8** (frontend base): F5 (Excel + mark-ready + emisión), F6, F7.
- **Iteración 8.5** (nuevos requisitos): R4, R5, R7, R1, R2, R3.
  - R4 (UUID v7) y R5 (código autogenerado) son backend, pero implican **reset
    de BD** (rompen los E2E actuales), por eso van en 8.5 y **no antes de F5**.
- **Iteración 9**: R6 (envío por email).

## Notas de deuda pendiente

- **T-095**: la superficie de endpoints oficial vs runtime se audita en
  `backend/tests/api/test_contract_surface.py` (paths + métodos). Se
  documentaron `/audit-logs/{id}`, `/email-logs/{id}` y `/template-versions`.
  `make api-diff` sigue siendo un chequeo **a nivel de esquema** (drf-
  spectacular no describe las respuestas manuales); sirve para detectar
  cambios rompientes, no para igualar el contrato línea a línea.
- **T-118 (rotación)**: implementado `rotation` en `PlacementBoundsMixin`
  (+migración 0011), serializers, composer ReportLab (pivote superior-izq.) y
  editor (Transformer con snaps a 0/90/180/270).
- **T-119 (texto enriquecido)**: implementado `bold`/`italic`/`underline` en
  `ParagraphFormat` (+migración), `resolve_style` en la whitelist de fuentes,
  composer (variantes de fuente + subrayado) y panel de formato del editor.
- **Editor (Konva Canvas Editor)**: cámara de `Stage` (zoom real), snapping
  a rejilla y entre objetos, panel de objetos accesible, multi-selección,
  rotación, estilos (negrita/cursiva/subrayado) y assets. Mejora futura:
  guías visuales en vivo durante el arrastre.

## Reglas de mantenimiento

1. El agente lo mantiene actualizado. Al cerrar cada tarea, cambia su
   estado a `done`. Al cerrar cada iteración, actualiza la tabla de
   progreso global.
2. Cada tarea nueva que aparezca se añade con un ID secuencial.
3. Las tareas bloqueadas se marcan con `blocked` y se documenta el motivo.
4. El backlog es un documento vivo. Se commitea junto con el código en
   cada cierre de iteración.

## Despliegue de producción (iter. de path `/cert`)

- **T-234 (despliegue path `/cert`)**: estado `done`. Artefactos en
  `docker-compose.prod.yml`, `deploy/`, `docs/deploy/produccion.md`. Verificado con
  Docker (imágenes `:prod`, rutas vía nginx). TLS lo termina el edge público (confirmado).
  Nota: estos bullets se numeraban T-130..T-133, IDs ya usados en la tabla del editor;
  se reasignaron a T-234..T-237.
- **T-235 (sin hardcodeos de API/base path)**: estado `done`; pruebas ejecutadas
  y en verde (ver iteraciones).
- **T-236 (IP de cliente tras proxies)**: `NUM_PROXIES` por entorno, por defecto
  `0`. Estado `done`; pruebas ejecutadas y en verde.
- **T-237 (secretos obligatorios en producción)**: `prod.py` rechaza el
  arranque sin `SECRET_KEY`, `JWT_SIGNING_KEY` o `DJANGO_FERNET_KEY`. Estado `done`;
  prueba `test_prod_settings.py` ejecutada y en verde.
- **T-238 (cookies de auth bajo base path)**: las cookies `access_token` y
  `refresh_token` usaban `path=/api` fijo; bajo `/cert` el navegador no las enviaba
  y el login fallaba (detectado con Playwright contra el stack `:prod`). El path se
  deriva de `APP_BASE_PATH` (RNF-23). Estado `done`.
- **T-239 (cabeceras de seguridad en HTML)**: las páginas servidas por Next no
  llevaban `nosniff`/`X-Frame-Options`/`Referrer-Policy`. Se añaden en
  `next.config.ts`; HSTS solo en build de producción (RNF-35). CSP pendiente.
  Estado `done`.
- **T-240 (assets estáticos bajo base path)**: el worker de pdf.js
  (`/pdf.worker.min.mjs`) y el logo de respaldo (`/logo.svg`) se pedían en la
  raíz del dominio; bajo `/cert` daban 404 y el editor de plantillas y el visor
  de PDF no renderizaban. Toda ruta a `public/` pasa por `assetPath()`, que
  antepone el base path derivado de `NEXT_PUBLIC_API_URL`. Estado `done`.
- **T-241 (eliminar objetos del editor)**: botón "Eliminar" por objeto en el
  panel "Objetos" (RN-06.11). El borrado existía (papelera y Supr) pero exigía
  seleccionar en el lienzo y no era descubrible. Estado `done`.
- **T-242 (tooltips en botones de ícono)**: componente `IconButton` con tooltip
  accesible, sin dependencias nuevas (RN-06.12). Estado `done`.
- **T-243 (QR como objeto propio)**: tipo `qr` en el editor con comportamiento
  propio por tipo (strategy), `asset_kind` en `ImagePlacementRead` y QR simulado
  en la vista previa (RN-06.13, RN-18.2). Estado `done`.
- **T-291 (D1, triggers)**: esquema aplicable en SQLite y triggers equivalentes (RNF-47). Estado `done`.
- **T-292 (D1, sonda real)**: comprobar en una base D1 los triggers, las restricciones `REGEXP`, el límite de 100 parámetros y `batch()` llamado desde el contenedor. Estado `in_progress`: hecho en D1 local (`make d1-probe`, sin fallos tras T-295); falta D1 real y el *outbound handler*.
- **T-293 (D1, backend de Django)**: motor de base de datos que habla con D1 y atomicidad de `UnitOfWork` (ADR-029, RN-09.23). Estado `done` en D1 local (`make d1-flows`, `make test-d1-engine`); sin probar en D1 real ni desde Containers.
- **T-294 (D1, concurrencia)**: los bloqueos ya van por `write_lease` (T-293). Queda que la suite sobre SQLite puro deje de fallar en 3 pruebas de `SELECT ... FOR UPDATE` y `flush` con tablas inmutables. Estado `pending`.
- **T-295 (D1, sin REGEXP)**: sustituir las 5 restricciones `CHECK` con `__regex` por una expresión portable y recrear los triggers que SQLite pierde al rehacer las tablas (RNF-47). Estado `done`.
- **T-296 (buscar participante por DNI)**: filtro `dni` en el listado de inscripciones y buscador en el detalle de la promoción (RN-03.8). Estado `done`.
- **T-297 (bug de tildes en PDF)**: normalizar a NFC el texto de los PDF y el nombre de la persona (RN-03.9, RN-07.6). Estado `done`.
- **T-298 (bug de firma rota)**: quitar del certificado las firmas digitales heredadas de la plantilla (RN-09.22). Estado `done`.
- **T-299 (limitación de firma visible)**: avisos en el panel de la orden y al subir la plantilla (RN-26.31). Estado `done`.
