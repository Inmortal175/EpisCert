# Registro de trazabilidad por iteración

Documento vivo que resume **qué se hizo, por qué y con qué evidencia** en
cada fase/iteración del proyecto. Complementa a `docs/spec/05-backlog.md`
(estado por tarea) y a los ADRs (decisiones).

## Fases previas (documentación y bootstrap)

| Fase | Alcance | Evidencia | Commit |
|---|---|---|---|
| 0 | Bootstrap Django + Docker (Makefile, compose, settings, tests movidos a `backend/`) | `pytest --collect-only` = 24 tests; `lint-imports` OK | `e8f7507` |
| A | Corrección de arquitectura (`.importlinter`, AGENTS, estructura, ADR-013) | `lint-imports` 4 contratos | `962362d` |
| A | PDFs de diagramas en `docs/diagrams/pdf/` | 17 PDFs | `49c68d3` |
| A | `.obsidian/` ignorado | `git ls-files` limpio | `b38f3a1` |
| A | `04-performance.md`, 17 `.puml`, README, ADR-012 | `plantuml -checkonly` 17/17 | `7de7f72` |
| B | Fechas de ADRs normalizadas | 5 archivos | `2fa4ee7` |
| B | ADR-001..008 inferidos y aceptados | 13 ADRs totales | `6d43d97` |

## Iteración 1 — Modelos Django + constraints + triggers (cerrada)

- **Objetivo:** poner verdes los tests de modelo de `test_invariants.py`
  (INV-01, INV-03, INV-04, INV-05, INV-09).
- **Entregado:** 16 modelos en `apps/persistence/models/` (+ `base.py`,
  `enums.py`), `DomainError` en `apps/domain/exceptions.py`, migraciones
  `0001_initial` (CHECKs INV-03, UNIQUEs INV-04/05/07) y
  `0002_invariants_triggers` (triggers INV-01 e INV-09).
- **Extra:** `tests/integration/test_db_enforcement.py` (6 tests SQL crudo).
- **Resultado:** 26 passed / 5 failed (los 5 rojos son de servicios aún no
  implementados). Cobertura 94%. `lint-imports` y `ruff` limpios.
- **Commit:** `63f7395`.

## Iteración 2 — Métodos de dominio (cerrada)

- **Objetivo:** puertos de repositorio (DIP) + `PersonResolver`,
  `SnapshotBuilder` e `IssuanceService` mínimo (INV-05, INV-08, INV-06).
- **Entregado:**
  - `apps/application/registry.py` (service locator).
  - Puertos en `apps/domain/repositories/` (Protocols) + `UnitOfWork`.
  - Adaptadores Django en `apps/persistence/repositories/`, registrados en
    `PersistenceConfig.ready()`.
  - `PersonResolver.resolve()` (INV-05), `SnapshotBuilder.build()` (INV-08),
    `generate_token()` (INV-07), `IssuanceService.issue()` (INV-06).
  - Tests unitarios puros: `test_snapshot_builder.py`, `test_token_generator.py`,
    `test_registry.py`.
- **Resultado:** 42 passed / 0 failed. Cobertura global 90%
  (`issuance/service.py` 95%, `snapshot.py`/`token.py`/`registry.py` 100%).
  `lint-imports` 4 kept; `ruff` limpio.
- **Deuda:** render y QR real son stubs (`pdf_uri="pending://..."`,
  `pdf_sha256="0"*64`); `AuditLog` de emisión queda `TODO(iter-5)`.
- **Commit:** `feat(application): add minimal IssuanceService and token tests`.

## Iteración 3 — ExcelIngestionService (cerrada)

- **Objetivo:** ingesta de Excel con idempotencia por SHA-256, upsert de
  personas y aislamiento de errores por fila (US-01, RF-04).
- **Entregado:**
  - `apps/application/excel_ingestion/`: `parser.py` (openpyxl
    `read_only=True, data_only=True`, sin ejecutar fórmulas), `report.py`
    (`IngestionReport`), `service.py` (`ExcelIngestionService`).
  - Puertos y adaptadores Django: `EnrollmentBatchRepository`,
    `FieldDefinitionRepository`, `AuditLogRepository`, y
    `PersonEnrollmentRepository` extendido (`exists`, `create`,
    `count_by_status`).
  - Migraciones `0003_person_enrollment_person_nullable` (ADR-014) y
    `0004_person_enrollment_unique_excluding_skipped` (ADR-015).
  - Tests: `test_excel_ingestion.py` (13 integración) y
    `test_excel_parser.py` (4 unitarios).
- **Resultado:** 59 passed / 0 failed. Cobertura global 89%
  (`excel_ingestion` parser/report 100%, service 96%). `lint-imports` 4
  kept; `ruff` limpio.
- **Decisiones:** ADR-014 (`person` nullable para filas no resolubles),
  ADR-015 (índice único parcial `WHERE status != 'skipped'`).
- **Deuda:** el endpoint HTTP (`T-034`) queda para Iteración 6; la rama
  defensiva `except` por fila (service.py 111-116) no se cubre por diseño.
- **Commit:** `feat(excel): add ExcelIngestionService with idempotency and error isolation`.

## Iteración 4 — TemplateVersionService + PlacementValidator (cerrada)

- **Objetivo:** validación pura de placements (INV-03/INV-09) y servicio de
  publicación/clonado de versiones de plantilla (US-02, US-03, RF-06/08).
- **Entregado:**
  - `apps/domain/validation/placement_validator.py` (`PlacementValidator`
    puro con `bounds_error`/`validate_bounds`/`coherence_error`/
    `validate_coherence`); el modelo delega en él (`save()`/`clean()`).
  - Puerto/adaptador `TemplateVersionRepository` (`get_for_update` con
    `select_for_update`, `get_published`, `create`, `mark_published`,
    `list_*_placements`, `clone_placements`).
  - `TemplateVersionService.publish()` y `.clone_version()` con
    `UnitOfWork`, `AuditLog` y copia profunda de placements.
  - Tests: `test_placement_validator.py` (13) y
    `test_template_version_service.py` (13, incluido concurrencia
    `slow`/`flaky`).
- **Resultado:** 85 passed / 0 failed. Cobertura global 89%
  (`template_version/service.py` 100%, `placement_validator.py` 96%).
  `lint-imports` 4 kept; `ruff` limpio.
- **Infra:** añadido `pytest-rerunfailures` (dev) y markers `slow`/`flaky`.
  Corregido `.env`: se quitó `DJANGO_SETTINGS_MODULE` para que pytest use
  `config.settings.test` (el env var tenía prioridad sobre el ini).
- **Deuda:** endpoints de templates (T-043) quedan para Iteración 6; el test
  de concurrencia es best-effort (la garantía real es `SELECT FOR UPDATE` +
  trigger INV-01).
- **Commit:** `feat(templates): add PlacementValidator and TemplateVersionService with publish and clone`.

## Iteración 5 — Rendering + QrGenerator (cerrada)

- **Objetivo:** render determinista de PDFs (texto + imágenes), generación
  del QR e inyección, y emisión completa con storage (RNF-03, RF-09/10,
  INV-07/08, ADR-005/006/016).
- **Entregado:**
  - `apps/domain/rendering/`: `font_whitelist`, `renderers`
    (text/date/number), `renderer_registry`, `paragraph_formatter`,
    `composers` (ReportLab + Overlay + metadata fija) y `qr_injector`.
  - `apps/domain/qr/generator.py` (`QrGenerator`, PNG determinista).
  - `apps/domain/storage/` (puerto) + `apps/infrastructure/storage/`
    (`LocalFilesystemStorage`, anti path-traversal).
  - `IssuanceService` completo: snapshot → render → QR → storage →
    `Certificate` + `VerificationToken` + `AuditLog`.
  - `AssetKind.QR` + migración `0005_asset_kind_qr` + ADR-016.
  - Tests: 8 render + 5 determinismo (incl. golden hash) + 6 QR + 7 storage
    + 9 emisión.
- **Resultado:** 144 passed / 0 failed. Cobertura global 92%. `lint-imports`
  4 kept; `ruff` limpio.
- **Determinismo:** hash de referencia
  `b9d4018ea28ee94173acae5318cc437eb7c75084c778db49b6a4b53bb3a2687a`
  (golden test en `test_render_determinism.py`).
- **Deuda:** endpoints HTTP (T-034, T-043, T-060..) para Iteración 6; la
  rama `except` defensiva de `ExcelIngestionService` y el pipeline de
  overlays presigned con imágenes siguen parcialmente sin cubrir.
- **Commit:** `feat(rendering): add RenderingService, QrGenerator and deterministic PDF composition`.

## Iteración 6 — Endpoints HTTP de administración + auth JWT (cerrada)

- **Objetivo:** API REST de administración con auth JWT en cookies, errores
  RFC 7807, paginación y OpenAPI (RF-01..RF-17, ADR-009/010/011).
- **Entregado:**
  - Auth: `CookieJWTAuthentication`, `/auth/{login,refresh,logout,me}`,
    `django-axes` (lockout RNF-30), cookies httpOnly + `SameSite=Strict`.
  - `apps/api/`: `exception_handler` (RFC 7807), `pagination`, `axes`,
    `schema` (extensión OpenAPI de auth), serializers y views por dominio.
  - Endpoints: certificate-types/fields, enrollments (+upload/mark-ready/
    issue/person-enrollments), templates/versions/placements/publish/preview,
    certificates (download/revoke), audit-logs.
  - Servicios: `EnrollmentService.mark_ready`, `IssuanceService.issue_batch`,
    `TemplateVersionService.create_version/preview`, `RevocationService`.
  - Nuevos puertos/repos: `EnrollmentRepository`, `TemplateRepository`,
    `CertificateRevocationRepository` y extensiones de los existentes.
  - `make schema-validate` (`spectacular --validate --fail-on-warn`).
- **Resultado:** 219 passed / 0 failed. Cobertura global 91%. `lint-imports`
  4 kept; `ruff` limpio; schema OpenAPI válido.
- **Incidencias resueltas:** `UniqueValidator` vs `DomainError` (409),
  `get_queryset` filtrando `get_object`, respuesta write→read en `create`,
  `http_method_names` bloqueando `@action`, warnings de drf-spectacular.
- **Deuda:** rate limiting fino de endpoints públicos (Iteración 7);
  `schemathesis` como contrato (deuda); endpoints de verificación pública.
- **Commit:** `feat(api): add admin endpoints with JWT auth`.

## Iteración 7 — Verificación pública (cerrada)

- **Objetivo:** exponer verificación pública por DNI y por QR sin exponer
  PII, con defensa en profundidad (rate limiting, respuesta uniforme,
  auditoría) — RF-11, RF-12, RF-20, RNF-06, RNF-08, RNF-24, RNF-25, ADR-011.
- **Entregado:**
  - `apps/application/verification/`: `dto.py` (DTOs `frozen` con lista
    blanca de campos) y `service.py` (`VerificationService.by_dni` /
    `.by_token`), con auditoría `verify_by_dni` / `verify_by_qr`.
  - Puertos extendidos (`PersonRepository.find_by_dni`,
    `CertificateRepository.list_by_person_dni`,
    `VerificationTokenRepository.find_by_token` / `increment_scan_count`)
    y adaptadores Django (`select_related`; `scan_count` con `F()` atómico).
  - `apps/api/`: `serializers/public.py`, `views/public.py`, `throttling.py`
    (`PublicIPThrottle`, `PublicDniThrottle`, `RateLimitHeadersMixin`) y
    `net.py`; URLs `/public/verify` y `/public/verify/{token}`.
  - `exception_handler`: mapeo `token_not_found` → 404, `token_expired` →
    410; 429 con `Retry-After` (desde `exc.wait`) y `AuditLog`
    `verify_rate_limited` best-effort.
  - Settings: `RATE_LIMIT_VERIFY_PER_IP`/`_DNI` (base 60/10 por min; test
    3/2 por min + `LocMemCache`); `cache.clear()` autouse en `conftest.py`.
  - Tests: 15 unit (fakes puros), 15 integración, 5 privacidad (RNF-06),
    7 rate limiting (incl. cabeceras y auditoría) y 1 `slow` de tiempo
    uniforme (<150 ms, best-effort).
- **Resultado:** 259 passed / 0 failed. Cobertura global 92%.
  `lint-imports` 4 kept; `ruff` limpio; `spectacular --validate
  --fail-on-warn` OK.
- **Decisiones:** D1 `LocMemCache` en tests; D2 best-effort de tiempo de
  respuesta con umbral 150 ms (no 50 ms) por ruido de CI; D3 throttles
  aplicados por vista (solo públicas), no globalmente.
- **Deuda:** los `AuditLog` de 429 son best-effort (si falla la escritura
  no rompe la respuesta); el rate limiting de `/public/verify` no cubre
  captcha/backoff exponencial (RF-20 RN-20.6, RF-21 RN-21.4) aún.
- **Commit:** `feat(api): add public verification endpoints with rate limiting`.

## Iteración 8.5 — Nuevos requisitos (R1–R7) (cerrada)

- **Objetivo:** incorporar UUID v7, código autogenerado, home pública con
  buscador, logo admin, visor de PDF en modal, herramientas del editor y
  envío por email (RF-01/22/23, RNF-38..42, ADR-018..021).
- **Entregado (backend):**
  - UUID v7 (`apps/domain/ids.py::new_id`, `UUIDModel` default v7, migración
    `0006`).
  - Código autogenerado `CT-{YYYY}-{NNNN}` (`CertificateTypeSequence`,
    `DjangoCertificateTypeRepository`, `CertificateTypeService`; `0007`).
  - `EmailSettings` singleton cifrado (Fernet/AES) + endpoints
    `GET/PUT /email-settings` y `POST /email-settings/test` (`0008`).
  - Envío de emails: puerto `EmailSender`, `GmailSmtpSender`,
    `EmailSendingService` (skips, rate limit, errores aislados),
    `POST /enrollments/{id}/send-emails`.
  - `EmailLog` + trigger de inmutabilidad (`0009`, `0010`).
- **Entregado (frontend):**
  - Home pública con `HomeSearch` (buscador DNI) + `Footer` (acceso admin) y
    `/verify` → redirect.
  - Logo en el panel admin (`public/logo.svg`, `NEXT_PUBLIC_LOGO_URL`).
  - `PdfViewerDialog` (modal con pdfjs; zoom, páginas, descargar, Esc) e
    integración en templates y certificados.
  - Herramientas del editor (snap, alineación, duplicar, capas, undo/redo) con
    atajos.
  - UI de email: `EmailSettingsForm`, `SendEmailsButton`, página de settings.
- **Resultado:** backend **302 passed** (cobertura **92%**); frontend
  **140 unit** + **24 E2E** verdes. `lint-imports` 4 kept; `ruff` limpio;
  `schema-validate` OK; `fe lint`/`fe type-check`/`fe types-check` OK.
- **Decisiones:** cifrado partido domain(puro)+infrastructure(settings); rate
  limit vía puerto `email_config`; UUID v7 normalizado a `uuid.UUID`; toolbar
  de alineación en la página del editor (Konva `Layer` solo admite nodos Konva).
- **Deuda:** frontend sin umbral de cobertura configurado (79%); duplicar un
  `FieldPlacement` no es persistible por INV (field único por versión) — útil
  para `ImagePlacement` a futuro; `/verify` usa `permanentRedirect` (308), no
  301 estricto.
- **Commits:** `ef442f7`, `49284bd`, `504ee6d`, `9baa538`, `d58113b`, `2ebfeff`,
  `031bc5d`, `7b7d155`, `6fab2ea`, `6268019`, `d26b407`.

## Convenciones de actualización

1. Al cerrar una tarea, su estado pasa a `done` en el backlog de inmediato.
2. Al cerrar una iteración, se actualiza la tabla de progreso global del
   backlog y se añade una sección aquí con objetivo, entregado, resultado y
   commit.
3. Las decisiones arquitectónicas se registran como ADR; las deuda técnica
   se anota como `TODO(iter-N)` en el código y en este registro.
