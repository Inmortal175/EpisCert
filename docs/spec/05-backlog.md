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
| 8 | 20 | 9 | 11 | 0 |
| 8.5 | 12 | 12 | 0 | 0 |
| 9 | 5 | 5 | 0 | 0 |
| Post-MVP | 7 | 0 | 7 | 0 |
| Total | 100 | 82 | 18 | 0 |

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
| T-083 | Página upload Excel | RF-04 | pending | T-080, T-034 |
| T-084 | Editor de plantillas (react-konva) | RF-06 | done | T-080, T-043 |
| T-085 | Página emisión | RF-09 | pending | T-080, T-064 |
| T-086 | Página verificación pública (DNI) | RF-11 | pending | T-080, T-072 |
| T-087 | Página verificación pública (QR) | RF-12 | pending | T-080, T-073 |
| T-088 | Deploy: `SECURE_PROXY_SSL_HEADER` + `USE_X_FORWARDED_HOST` para el proxy same-origin (ADR-017) | ADR-017, RNF-30 | pending | T-080 |
| T-089 | Página admin: plantillas (lista + crear) | RF-06 | done | T-080 |
| T-090 | Página admin: promociones (lista + detalle) | RF-03, RF-04 | done | T-080 |
| T-091 | Página admin: certificados (lista + detalle + revoke + download) | RF-13, RF-15 | done | T-080 |
| T-092 | Página admin: auditoría (lista + filtros) | RF-14 | done | T-080 |
| T-093 | Contrato OpenAPI: paginación de `/templates` + `GET /certificates` | RF-06, RF-13 | done | T-060 |
| T-094 | Arreglar `make api-diff`: fijar versión de oasdiff + `--strip-prefix-revision` + documentar uso | — | pending | — |
| T-095 | Auditar endpoints del backend vs contrato (autogenerados) y decidir cuáles deben existir | — | pending | T-093 |
| T-096 | Servir assets de imagen (firma, sello, logo) en el editor | RF-06 | pending | T-089 |
| T-097 | BD de test dedicada para E2E (evitar flakiness por datos acumulados) | — | pending | — |
| T-098 | Gestión de assets de imagen en el editor (subir/seleccionar firma, sello, logo). Complementa T-096 (servir) | RF-06 | pending | T-096 |
| T-099 | Exponer `errors_csv_url` / descarga CSV de errores de ingesta (`IngestionReport`) | RF-04 | pending | T-034 |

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

## Backlog post-MVP

| ID | Tarea | Origen | Estado | Deps |
|---|---|---|---|---|
| T-117 | Editor: selección múltiple (Shift+click) | US-02 | pending | T-107..T-111 |
| T-118 | Editor: rotación de placements | US-02 | pending | T-107..T-111 |
| T-119 | Editor: texto enriquecido | US-02 | pending | T-107..T-111 |
| T-120 | Adjuntar el PDF del certificado en el email (hoy solo enlace) | RF-22, RN-22.5 | pending | T-113 |
| T-121 | Route handler para `/verify` con 301 estricto (hoy `permanentRedirect` = 308) | RF-23, US-05 | pending | T-104 |
| T-122 | Configurar umbral de cobertura del frontend (≥75%) en `vitest.config.ts`/CI | RNF-43 | pending | T-116 |
| T-123 | Deshabilitar "duplicar" para `FieldPlacement` (INV-09: field único por versión); habilitar solo para `ImagePlacement` | US-02, INV-09 | pending | T-109 |

## Orden de fases (secuenciación)

- **Iteración 8** (frontend base): F5 (Excel + mark-ready + emisión), F6, F7.
- **Iteración 8.5** (nuevos requisitos): R4, R5, R7, R1, R2, R3.
  - R4 (UUID v7) y R5 (código autogenerado) son backend, pero implican **reset
    de BD** (rompen los E2E actuales), por eso van en 8.5 y **no antes de F5**.
- **Iteración 9**: R6 (envío por email).

## Reglas de mantenimiento

1. El agente lo mantiene actualizado. Al cerrar cada tarea, cambia su
   estado a `done`. Al cerrar cada iteración, actualiza la tabla de
   progreso global.
2. Cada tarea nueva que aparezca se añade con un ID secuencial.
3. Las tareas bloqueadas se marcan con `blocked` y se documenta el motivo.
4. El backlog es un documento vivo. Se commitea junto con el código en
   cada cierre de iteración.
