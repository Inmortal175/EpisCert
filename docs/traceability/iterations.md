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

## Iteración 10 — Corrección de bugs del editor y endurecimiento (cerrada)

- **Objetivo:** corregir los defectos reportados del editor de plantillas
  (re-alta de campo, formato en vivo, QR) y endurecer emisión/revocación con
  pruebas que expongan bugs ocultos por el manejo transaccional de pytest
  (RF-06/07/09/10/13; RN-06.8/07.5/09.7/09.8/10.6/13.4).
- **Hallazgo raíz:** `pdf-canvas.tsx` tenía un error de sintaxis
  (`className 0 "..."`) que impedía compilar el lienzo; de ahí que el formato,
  el QR y los objetos del editor no funcionaran.
- **Entregado (frontend):**
  - `pdf-canvas.tsx` corregido (Stage `className="bg-white shadow"`).
  - `placements-layer.tsx` redibuja el texto del campo con el
    `ParagraphFormat` en tiempo real (tamaño, color, fuente, alineación,
    valign, negrita/cursiva/subrayado, mayúsculas, prefijo/sufijo).
  - `AssetPalette` "Agregar QR" idempotente (no duplica; selecciona el
    existente) y render del asset en el lienzo.
  - Paleta de campos: regresión que garantiza la re-alta tras eliminar.
- **Entregado (backend):**
  - `IssuanceService.issue_batch` envuelto en `uow.atomic()` (el
    `SELECT ... FOR UPDATE` ya no falla en autocommit y las transiciones de
    estado son atómicas).
  - `data_snapshot.schema.json` empaquetado en
    `apps/application/issuance/schemas/` (la emisión ya no depende de `docs/`).
  - `DjangoCertificateRevocationRepository.create` traduce el
    `IntegrityError` del `OneToOne` a `DomainError("already_revoked")` (409).
- **Tests nuevos:** `tests/integration/test_issuance_batch_transaction.py`
  (`django_db(transaction=True)` para reproducir autocommit),
  `tests/integration/test_revocation_repository.py`, schema empaquetado en
  `tests/unit/test_snapshot_builder.py`; frontend: formato en vivo (4),
  re-alta de campo (1), QR idempotente (1) e imagen/QR en el lienzo (1).
- **Resultado:** backend suite completa verde; frontend **229 unit verdes**.
  `lint-imports` 4 kept; `ruff` limpio; `eslint`/`tsc --noEmit` OK.

## Iteración 11 — Verificación por QR y descarga pública (cerrada)

- **Objetivo:** que el interesado pueda verificar por QR y ver/descargar su
  certificado sin sesión de administrador (RF-12, RF-15; RN-12.6, RN-15.3/15.4/15.5).
- **Hallazgos:**
  - El QR se generaba con `{PUBLIC_BASE_URL}/verify/{token}` y `PUBLIC_BASE_URL`
    apuntaba al backend (`:8000`), que no tiene ruta `/verify`; el QR daba 404.
  - No existía descarga pública: `/certificates/{id}/download` exige JWT de
    admin y la verificación por token no ofrecía ver/descargar.
- **Entregado:**
  - `PUBLIC_BASE_URL` (`.env`, `.env.example`, default en `base.py`) apunta al
    frontend (`http://localhost:3000`); afecta QR y enlaces de email.
  - `VerificationService.document_by_token()` (nuevo DTO interno
    `CertificateDocument`) y endpoint `GET /api/v1/public/certificates/{token}/download`
    (AllowAny + throttle por IP, `Content-Disposition: attachment`, 404/410 igual
    que la verificación; revocados descargables).
  - Contrato OpenAPI del endpoint + `types.d.ts` regenerado (`make fe-types`).
  - `TokenVerification` con botones "Ver certificado" (modal `PdfViewerDialog`)
    y "Descargar certificado".
- **Tests:** `tests/integration/test_public_download.py` (4) y 3 nuevos en
  `tests/unit/components/public/TokenVerification.test.tsx`.
- **Verificación en vivo (stack Docker):** emitido un certificado nuevo con
  `PUBLIC_BASE_URL=http://localhost:3000`; descarga 200 `application/pdf`
  (12 274 bytes) por el proxy `:3000` y directo `:8000`; token inválido → 404
  `token_not_found`; revocado → descarga 200; página `/verify/{token}` → 200.
- **Resultado:** backend suite verde; frontend **232 unit verdes**;
  `lint-imports` 4 kept; `ruff`, `eslint` y `tsc --noEmit` OK; `make verify` OK.

## Iteración 12 — Búsqueda pública profesional (cerrada)

- **Objetivo:** convertir la home de verificación por DNI en una página de
  utilidad profesional (RF-11, RF-15; RN-11.6/11.7, US-05).
- **Investigación:** patrones de portales de verificación (utilidad sobria,
  estado en lenguaje claro con badges, resultado compacto, mínimo de datos,
  tabla accesible, móvil primero, `aria-live` para anunciar el resultado).
- **Entregado (backend):** `certificate_code` (no PII) en `CertificateSummary`
  (DTO → servicio → serializer) disponible en `GET /public/verify?dni=`;
  contrato OpenAPI + `types.d.ts` regenerados; whitelist de privacidad
  actualizada.
- **Entregado (frontend):**
  - `CertificateActions` (componente reutilizable): ver en modal
    (`PdfViewerDialog`) y descargar por token; reutilizado por la búsqueda y la
    verificación por QR.
  - Home rediseñada: hero institucional azul con logo, tarjeta de búsqueda
    prominente, resultados en **tabla accesible** (desktop) y **tarjetas**
    (móvil), badges de estado, contador y región `aria-live`.
- **Tests:** +6 en `HomeSearch.test.tsx` (tabla, acciones, modal, vacío, error,
  revocado) y backend `test_verify_by_dni_returns_certificate_code`.
- **Verificación en vivo:** búsqueda por DNI en el navegador (Chromium) con
  tabla, badges y botones Ver/Descargar funcionando.
- **Resultado:** backend suite verde; frontend suite verde; `lint-imports`,
  `ruff`, `eslint`, `tsc --noEmit`, `types-check` y `make verify` OK.

## Iteración 13 — Filtros y exportación de la búsqueda pública (cerrada)

- **Objetivo:** enriquecer la búsqueda pública con filtros y exportación
  (RF-11; RN-11.8/11.9, US-05).
- **Entregado (frontend):**
  - Helpers puros `filterCertificates`/`uniqueTypes`
    (`lib/public/certificates.ts`) y CSV `toCsv`/`downloadCsv`
    (`lib/csv.ts`, RFC 4180 + BOM UTF-8).
  - Barra de filtros en `HomeSearch` (estado y tipo, client-side, sin nuevas
    llamadas), contador filtrado/total y botón "Exportar CSV" de los
    resultados filtrados (nombre `certificados-{dni}.csv`).
- **Tests:** `tests/unit/lib/csv.test.ts` (4), `tests/unit/lib/public/certificates.test.ts`
  (4) y +3 en `HomeSearch.test.tsx`.
- **Verificación en vivo (Chromium):** DNI 88888888 → 3 filas; filtro por tipo
  → 1 fila; "Exportar CSV" → `certificados-88888888.csv`.
- **Resultado:** frontend suite verde; `eslint` y `tsc --noEmit` OK;
  `types-check` sin drift; `make verify` OK.

## Iteración 14 — Paginación configurable e interfaz adaptable (cerrada)

- **Objetivo:** paginación editable en tamaño (5/10/15/20/100) en todas las
  tablas e interfaz adaptable a cualquier dispositivo (RF-11; RNF-44,
  RN-11.10, US-05).
- **Entregado (frontend):**
  - `Pagination` compartido con selector "Filas por página"
    (5/10/15/20/100) y layout responsive (columna en móvil, fila en
    escritorio); el selector solo aparece si se provee `onPageSizeChange`.
  - Búsqueda pública: paginación client-side (default 10), reinicio a página 1
    al buscar/filtrar/cambiar tamaño; filtros y exportación reflowables.
  - Tablas de admin (`certificates`, `enrollments`, `templates`, `audit`,
    `certificate-types`, `person-enrollments`): `pageSize` en el query key y en
    la llamada al API (`page_size`), con selector de tamaño.
- **Tests:** +3 en `pagination.test.tsx` (selector presente/ausente, opciones
  5/10/15/20/100, callback) y +1 en `HomeSearch.test.tsx` (paginación +
  cambio de tamaño).
- **Verificación en vivo (Chromium):** DNI 66666666 con 12 certificados →
  "Página 1 de 2" (10 filas por default); tamaño 5 → "Página 1 de 3" (5 filas);
  "Siguiente" → "Página 2 de 3"; opciones del selector
  `[5,10,15,20,100]`; en viewport 390px el overflow horizontal es **0 px**.
- **Resultado:** frontend suite verde (**251 unit**); `eslint`/`tsc --noEmit`
  OK; `types-check` sin drift; `make verify` OK (**79 requisitos**).

## Iteración 15 — Defaults de paginación (cerrada)

- **Objetivo:** que todas las tablas inicien en **10 filas** y la búsqueda
  pública de certificados en **5** (RF-11, RNF-44, RN-11.10).
- **Entregado:**
  - Backend: `StandardPagination.page_size` y `REST_FRAMEWORK.PAGE_SIZE` → **10**.
  - Frontend admin (`certificates`, `enrollments`, `templates`, `audit`,
    `certificate-types`, `person-enrollments`): `pageSize` default **10**.
  - Búsqueda pública (`HomeSearch`): `DEFAULT_PAGE_SIZE` → **5**.
- **Tests:** backend `test_list_certificates`/`test_list_certificate_types`
  esperan `page_size == 10`; en frontend, `HomeSearch` verifica 5 filas por
  defecto y el cambio a 10.
- **Resultado:** backend y frontend verdes; `eslint`/`tsc --noEmit` OK;
  `make verify` OK.

## Iteración 16 — Iconos en la barra de menú del admin (cerrada)

- **Objetivo:** mejorar la navegación del panel admin con iconos (RNF-12).
- **Entregado (frontend):** `admin-shell.tsx` con un icono lucide por ítem
  (Panel, Tipos de certificado, Promociones, Plantillas, Certificados,
  Auditoría, Configuración) e icono en "Cerrar sesión"; los iconos son
  decorativos (`aria-hidden`) para no alterar el nombre accesible del enlace.
- **Tests:** `AdminShell.test.tsx` verifica que cada enlace de la barra tiene
  un `svg` (y que existen 7 ítems).
- **Resultado:** frontend suite verde; `eslint`/`tsc --noEmit` OK.

## Iteración 17 — Lienzo del editor con estilo Canva (cerrada)

- **Objetivo:** mejorar el editor de plantillas con una hoja que "flota" sobre
  un área de trabajo contrastada (RF-06, RN-06.9, US-02).
- **Hallazgo:** el intento previo puso `className` (CSS) sobre `KonvaImage`,
  que es un nodo Konva (no DOM): la sombra nunca se aplicaba. El `className`
  correcto va en el `Stage` (contenedor DOM del canvas).
- **Entregado (frontend):**
  - `pdf-canvas.tsx`: `Stage` con `bg-white shadow-[0_22px_45px_-15px_...]
    ring-1 ring-black/10` (sombra marcada de "papel flotante").
  - Página del editor: área de trabajo `bg-slate-200` (contraste claro con la
    hoja) y la hoja centrada (`flex justify-center`).
- **Tests:** `pdf-canvas.test.tsx` verifica que el `Stage` lleva clase de
  sombra; la página del editor verifica el fondo contrastado del área.
- **Verificación visual (Chromium):** captura del editor con login temporal
  (contraseña restaurada después): hoja blanca con sombra sobre fondo gris.
- **Resultado:** frontend suite verde; `eslint`/`tsc --noEmit` OK.

## Iteración 18 — Vista previa con el fondo de la plantilla (cerrada)

- **Objetivo:** que la vista previa muestre el PDF subido como fondo, no solo
  los campos (RF-18, RN-18.1, US-02).
- **Diagnóstico:** `RenderingService.render` elegía `ReportLabComposer`
  (página en blanco) cuando `pdf_presigned=false`, así que la vista previa de
  una plantilla no pre-firmada perdía el diseño de fondo (el editor sí lo
  mostraba). ADR-005 mantiene esa regla para la **emisión**.
- **Entregado (backend):**
  - `RenderingService.render(..., *, with_background=False)` fuerza el
    `OverlayComposer` (fondo + contenido) sin alterar el comportamiento de la
    emisión.
  - `TemplateVersionService.preview()` renderiza con `with_background=True` y
    **degrada** a la composición sin fondo si el PDF no está disponible
    (`_background_available`), para no romper versiones con `pdf_uri` no
    recuperable.
- **Tests:** `test_render_with_background_overlays_base_pdf` y
  `test_preview_includes_uploaded_background` (el fondo "FONDO-PREVIEW" y el
  nombre de ejemplo aparecen en el PDF).
- **Verificación en vivo:** `POST /template-versions/{id}/preview` →
  texto extraído `'Certificado de prueba\n...\nJuan\n'` (fondo + campo).
- **Resultado:** backend suite verde; `ruff` limpio; `make verify` OK.

## Iteración 19 — Versión vigente explícita y rollback (cerrada)

- **Objetivo:** resolver qué versión usa la emisión cuando hay varias
  publicadas y permitir **volver a una versión anterior sin duplicar**
  (RF-08; RN-08.4/5, US-03).
- **Decisión (ADR-022):** separar **publicado** (inmutable) de **vigente**.
  `CertificateType.active_version` apunta a la versión que se usa al emitir.
  Se eligió por tipo de certificado (coincide con la resolución de emisión),
  activación automática al publicar y rollback activando una versión ya
  publicada (no se crea ni duplica ninguna `TemplateVersion`).
- **Entregado:**
  - Modelo `CertificateType.active_version` (+ migración
    `0012_certificatetype_active_version`); `get_published_for_certificate_type`
    prioriza la vigente y cae a "mayor número" si no hay (compatibilidad).
  - `publish()` activa automáticamente; `activate()` (rollback) con
    `POST /template-versions/{id}/activate`; `is_active` en el serializer;
    `version_not_published` → 409. Endpoint y `is_active` en el contrato OpenAPI
    (+ `types.d.ts`).
  - Frontend: badge **"Vigente"** y botón **"Usar esta versión"** (con
    confirmación) en la lista de versiones.
- **Tests:** servicio (`test_publish_sets_active_version`,
  `test_activate_switches_active_version_without_new_version`,
  `test_activate_requires_published_version`), emisión
  (`test_issue_batch_uses_active_version_after_rollback`), API
  (`test_activate_version_endpoint`, `test_activate_draft_returns_409`) y
  frontend (badge + rollback).
- **Resultado:** backend y frontend verdes; `lint-imports`, `ruff`, `eslint`,
  `tsc --noEmit`, `types-check` y `make verify` OK.

## Iteración 20 — Agregar personas después de emitir (cerrada)

- **Objetivo:** permitir agregar participantes cuando la promoción ya está
  `ready` o `issued`, y emitir solo a los nuevos con la versión **vigente**
  (RF-03, RF-04, RF-05; RN-04.8/11).
- **Decisión:** alta unitaria y carga Excel permitidas en `draft`, `ready` e
  `issued`; bloqueadas en `issuing`/`archived` (nuevo código
  `enrollment_not_editable` → 409). Los nuevos quedan `pending`; para emitirlos
  se vuelve a marcar `ready` y se emite (`issue_batch` solo procesa `pending`
  e ignora los ya emitidos; usa la vigente y no altera certificados previos).
- **Entregado:**
  - `ParticipantService.add` y `ExcelIngestionService.ingest` con el nuevo
    guard; mapeo/mensaje `enrollment_not_editable`.
  - Frontend: `IssuePanel` habilita "Marcar como lista" también en `issued`.
- **Tests:** `test_add_participant_on_ready_enrollment_succeeds`,
  `test_add_participant_on_issued_enrollment_succeeds`,
  `test_add_participant_while_issuing_returns_409`,
  `test_ingest_blocked_while_issuing` y `IssuePanel` ("issued").
- **Resultado:** backend y frontend verdes.

## Iteración 21 — El certificado conserva el fondo de la plantilla (cerrada)

- **Objetivo:** que el PDF del certificado emitido muestre el PDF de la
  plantilla usado como fondo (RF-09, RN-09.9).
- **Diagnóstico:** la emisión elegía `ReportLabComposer` (página en blanco)
  cuando `pdf_presigned=false`, perdiendo el diseño de fondo (la vista previa ya
  lo incluía desde la Iteración 18).
- **Entregado (backend):** `IssuanceService._render_pdf` renderiza con
  `with_background=True` cuando el fondo está disponible
  (`_background_available`) y **degrada** a sin fondo si no es recuperable. El
  flag `pdf_presigned` sigue controlando las imágenes `only_if_presigned_false`.
  Se enmienda ADR-005.
- **Tests:** `test_issue_keeps_template_background` (el PDF emitido contiene el
  texto del fondo y el campo).
- **Resultado:** backend suite verde; `ruff` limpio; `make verify` OK.

## Iteración 22 — Consistencia: regenerar PDFs de certificados existentes (cerrada)

- **Objetivo:** dejar el sistema **consistente**: los certificados emitidos antes
  de RN-09.9 se regeneran con el render actual (con fondo de plantilla) reusando
  su token (RF-09, RN-09.10).
- **Entregado:**
  - `IssuanceService.rerender(certificate)`: reconstruye el PDF desde
    `data_snapshot` + `template_version` (con fondo si está disponible),
    reinyecta el QR con el **mismo** `VerificationToken`, actualiza
    `pdf_uri`/`pdf_sha256` y audita `certificate_rerendered`.
  - Comando `manage.py rerender_certificates [--dry-run]`.
  - Ejecutado en dev: `regenerados=19 errores=0`.
- **Tests:** `test_rerender_rebuilds_pdf_with_background` (tras simular un
  certificado sin fondo, la regeneración incluye el fondo y conserva el token).
- **Nota:** si la plantilla no tiene un PDF real recuperable, no hay fondo que
  mostrar (degradación prevista); las plantillas subidas por la UI sí lo tienen.
- **Resultado:** backend suite verde; `ruff` limpio; `make verify` OK.

## Iteración 23 — Información relevante en el panel admin (cerrada)

- **Objetivo:** que el administrador vea datos útiles (nombres, DNI, tipo,
  código) en lugar de UUIDs truncados (RF-03, RF-13; RN-03.5/13.5).
- **Entregado (backend):** serializers admin enriquecidos:
  `PersonEnrollmentRead` (full_name, dni, email), `CertificateRead`
  (certificate_type_name, certificate_code, full_name) y `EnrollmentRead`
  (certificate_type_name); `select_related` para evitar N+1. Contrato OpenAPI +
  `types.d.ts`.
- **Entregado (frontend):**
  - Inscripciones (detalle): la columna "Persona" muestra **nombre + DNI**
    (o "Sin identificar").
  - Certificados: columnas **Titular**, **Tipo** (nombre) y **Código**
    (código del certificado).
  - Promociones: nueva columna **Tipo** (nombre del tipo de certificado).
- **Tests:** `test_person_enrollment_response_includes_holder_info`,
  `test_list_certificates_includes_holder_and_type` y los tests de las páginas.
- **Resultado:** backend y frontend verdes; `ruff`, `eslint`, `tsc --noEmit`,
  `types-check` y `make verify` OK.

## Iteración 24 — El panel de Recursos no lista el QR (cerrada)

- **Contexto:** en el editor aparecían varios QR en "Recursos" con imagen rota.
  No era un bug del sistema: el botón "Agregar QR" usa el **singleton**
  (`POST /assets/qr`), así que en uso normal hay **1 QR**. Los duplicados eran
  assets QR creados **directamente por los scripts de prueba** (sin pasar por el
  endpoint singleton), con `uri=memory://...` (sin archivo).
- **Entregado (frontend):** `AssetPalette` filtra `kind="qr"`; el panel lista
  solo firma/sello/logo y el QR se agrega con su botón dedicado (RF-10,
  RN-10.7).
- **Tests:** `AssetPalette` (no lista QR; el botón "Agregar QR" sigue).
- **Nota (datos de dev):** los QR de prueba están referenciados por
  `ImagePlacement` de versiones publicadas (inmutables), por lo que no se borran
  sin romper esas plantillas de prueba; en un entorno limpio no aparecen.
- **Resultado:** frontend verde; `eslint`/`tsc --noEmit` OK.

## Iteración 25 — Corregir datos y reintentar emisión (cerrada)

- **Objetivo:** que el admin pueda **corregir los datos del titular** y
  **reintentar** una emisión fallida (RF-03, RF-16; RN-03.6, RN-16.1/2/3).
- **Entregado (backend):**
  - `PATCH /persons/{id}` (nombre/DNI/email) vía
    `ParticipantService.update_person` con validación de DNI único
    (`dni_already_exists` → 409) y auditoría `person_updated`.
  - `POST /enrollments/{id}/person-enrollments/{pe_id}/retry`: revierte
    `error → pending` (limpia el mensaje) y audita `issuance_retry`;
    `participant_not_error` → 409. `PersonEnrollmentRepository.get`/
    `mark_pending`.
  - Contrato OpenAPI (`/persons/{id}`, retry) + `types.d.ts`.
- **Entregado (frontend):** acciones por fila en el detalle de la promoción:
  **"Editar datos"** (diálogo nombre/DNI/email) y **"Reintentar"** (solo en
  `error`).
- **Tests:** `test_update_person_data`,
  `test_update_person_duplicate_dni_returns_409`,
  `test_retry_failed_person_enrollment`, `test_retry_non_error_returns_409` y
  el test de página (reintento).
- **Nota:** editar la persona afecta a **emisiones futuras**; los certificados
  ya emitidos conservan su snapshot (no cambian).
- **Resultado:** backend y frontend verdes; `lint-imports`, `ruff`, `eslint`,
  `tsc --noEmit`, `types-check` y `make verify` OK. RF-16 deja de ser *gap*.

## Iteración 26 — Confirmaciones en acciones irreversibles (cerrada)

- **Objetivo:** dejar de tratar al admin como infalible en acciones
  irreversibles (RF-05, RF-09; RN-05.3, RN-09.11).
- **Entregado (frontend):** `IssuePanel` envuelve **"Marcar como lista"** y
  **"Emitir certificados"** en `ConfirmDialog` (con descripción del impacto y
  estado pendiente). El resto de acciones destructivas ya confirmaban
  (publicar, activar versión, eliminar borrador, desactivar tipo, revocar,
  enviar emails).
- **Tests:** `IssuePanel` (confirmar → marcar lista; confirmar → emitir y ver
  resultado).
- **Resultado:** frontend verde; `eslint`/`tsc --noEmit` OK.

## Iteración 27 — Editar promoción, participante, campo y plantilla (cerrada)

- **Objetivo:** cerrar los huecos de edición del panel (RF-02, RF-03, RF-04, RF-06).
- **Entregado (backend + frontend):**
  - **Promoción** `PATCH /enrollments/{id}`: nombre siempre; `issue_date` solo
    en `draft`/`ready` (`enrollment_locked` → 409). Diálogo "Editar" en el
    detalle.
  - **`row_data` del participante** `PATCH .../person-enrollments/{pe_id}`
    (bloqueado si `issued`/`skipped` → `participant_locked`); se expone
    `row_data` en el serializer admin y el diálogo de participante edita los
    campos propios de la promoción.
  - **Campo** `PATCH`/`DELETE /certificate-types/{id}/fields/{field_id}`
    (bloqueo si el campo está usado en una plantilla → `field_has_placements`);
    botones editar/eliminar en `FieldsManager`.
  - **Plantilla** `PATCH /templates/{id}` (nombre/activo) + diálogo "Editar".
  - Contrato OpenAPI + `types.d.ts`.
- **Tests:** `test_edits.py` (7), `test_enrollments` (PII/row_data),
  `FieldsManager`, páginas de inscripciones y plantillas.
- **Resultado:** backend y frontend verdes; `lint-imports`, `ruff`, `eslint`,
  `tsc --noEmit`, `types-check` y `make verify` OK.

## Iteración 28 — Breadcrumb en dashboard admin (cerrada)

- **Objetivo:** cerrar el único hueco de navegación con breadcrumbs en el panel
  admin: agregar breadcrumb al dashboard (RNF-12).
- **Entregado (frontend):**
  - `app/admin/page.tsx`: reemplazó el `<h1>`/`<p>` manual por `PageHeader`
    con `breadcrumbs={[{label:"Administración"}]}` para consistencia visual y
    navegacional con las otras 17 páginas de admin.
  - Test: `tests/unit/app/admin/page.test.tsx` (importa y renderiza).
- **Resultado:** frontend verde; test rojo→verde; `eslint` sin warnings; commit
  `chore(frontend): add breadcrumb to admin dashboard (T-187)`.

## Iteración 29 — Tema visual configurable (branding) (cerrada)

- **Objetivo:** implementar configuración dinámica de color primario + logo (de propósito general, editable desde admin, no hardcodeada). Completar el sistema de tema visual SSR sin FOUC (RF-24, INV-13, US-11).
- **Entregado (backend):**
  - Modelo `ThemeSettings` (singleton: `id=1`, `CheckConstraint(Q(id=1))`), fields: `primary_color` (hex validator), `logo_asset` (FK nullable a Asset).
  - Serializers: `ThemeSettingsReadSerializer` (incluye `logo_url` derivado), `ThemeSettingsWriteSerializer`.
  - Vistas: `ThemeSettingsView` (GET/PUT admin autenticado), `PublicThemeSettingsView` (GET público, color + logo_url), `PublicThemeLogoView` (GET público, streamer binario del logo singleton, cache immutable 1 año, endpoint acotado sin ID en URL).
  - URLs: `path("theme-settings", ...)`, `path("public/theme-settings", ...)`, `path("public/theme-settings/logo", ...)`.
  - Migración `0013_themesettings`.
  - Tests: `test_theme_settings.py` (4 tests: default sin fila BD, reject hex inválido, upsert singleton, constraint BD).
- **Entregado (frontend):**
  - `lib/theme/contrast.ts`: WCAG luminancia relativa + `getForegroundColor()` para elegir blanco/negro legible.
  - `lib/api/resources/theme.ts`: helpers puros `getThemeSettings`, `updateThemeSettings`, `getPublicThemeSettings` (con cache revalidate=60s en SSR).
  - `app/layout.tsx`: fetchea `getPublicThemeSettings()` con timeout 300ms + fallback default, inyecta `<style>{--primary, --primary-foreground}</style>` inline → evita FOUC sin cliente provider.
  - Hub `/admin/settings/page.tsx`: cards navegan a Email + Branding.
  - Página `/admin/settings/branding/page.tsx` + componente `BrandingSettingsForm`: input hex + color picker nativo + preview en vivo con contraste dinámico.
  - Actualización de `/admin/settings/email/page.tsx` con breadcrumbs.
  - Sidebar admin: navega a `/admin/settings` (hub único, no `/admin/settings/email`).
  - Logos dinámicos: `admin-shell.tsx` y `home-search.tsx` prefieren `themeSettings.logo_url` (fallback `NEXT_PUBLIC_LOGO_URL`/`/logo.svg`).
  - Tokens de color: `globals.css` agrega `--success` y `--success-foreground` (verde fijo, independiente del theme configurable; convención de estado/accesibilidad).
  - i18n: `admin.settings` y `admin.settings.branding` en `messages/es-PE.json`.
  - Tests: `layout.test.tsx` (fetch exitoso + fallback timeout), `branding-settings-form.test.tsx` (renderizado + campos), `contrast.test.ts` (WCAG lógica).
- **Resultado:** backend `pytest tests/api/test_theme_settings.py` = 4 passed. Frontend: tests rojo→verde; `eslint`, `tsc --noEmit` OK. `lint-imports` y `ruff` limpios.
- **Arquitectura:** singleton sin cifrado (color no es secreto), logo via endpoint público acotado sin ID (mismo patrón que `PublicCertificateDownloadView`), SSR inline evita protocolo cliente para FOUC.
- **Decisiones clave:** ADR-024 (SSR inline vs client provider, FK+endpoint acotado vs reabrir `AssetViewSet.content`, por qué `--success` queda fuera de configurable).
- **Commit:** `feat(iteration-29): theme branding configurable (RF-24, INV-13, US-11)`.

## Iteración 30 — Sidebar admin responsive en móvil (cerrada)

- **Objetivo:** hacer la barra lateral del admin responsive en dispositivos móviles (RNF-44: "Interfaz adaptable a cualquier dispositivo"). En viewport móvil (< md), ocultar el sidebar y mostrar un botón hamburguesa que abre un drawer con la navegación.
- **Entregado (frontend):**
  - `components/admin/admin-nav.tsx`: componente reutilizable de navegación que recibe `pathname` (para marcar activos) y `onNavigate` opcional (callback para cerrar drawer). Exporta `NAV_ITEMS` para reutilización.
  - `components/ui/sheet.tsx`: drawer posicionado a la izquierda (Radix Dialog + animaciones de translate horizontal). Análogo a `dialog.tsx` pero para panels laterales.
  - `admin-shell.tsx`: refactorizado:
    - Desktop: sidebar desktop (`hidden md:block`) reutiliza `AdminNav`.
    - Mobile: botón hamburguesa (Menu icon, `md:hidden`) abre `Sheet` que contiene `AdminNav` + logo.
    - Estado local `isDrawerOpen` para controlar apertura/cierre del drawer.
    - Navegación automáticamente cierra el drawer (callback `onNavigate`).
  - `tests/unit/components/admin/admin-shell.test.tsx`: 6 tests rojo→verde:
    - Renderiza hamburguesa en móvil.
    - Click hamburguesa abre drawer.
    - Drawer contiene los 7 items de navegación.
    - Sidebar desktop oculto en móvil, visible en md+.
    - Botón logout presente.
- **Resultado:** frontend tests rojo→verde; `eslint`, `tsc --noEmit` OK. NAV_ITEMS centralizado (no se duplica entre desktop y drawer).
- **Arquitectura:** extraer componentes reutilizables reduce DRY violations y simplifica testing.
- **Deuda:** el drawer cierra automáticamente en navegación (por diseño del Link de Next.js que hace full page nav); en fase 2 si hubiera SPA-like routing, se usaría `useRouter.push()` + callback explícito.
- **Commit:** `feat(iteration-30): responsive admin sidebar with mobile drawer (RNF-44)`.

## Iteración 31 — Rediseño visual de verificación pública (cerrada)

- **Objetivo:** pulir la página de verificación pública de certificados, utilizando tokens de color dinámicos (del tema configurable) y agregar navegación de retorno clara (US-11, RF-24, INV-13).
- **Entregado (frontend):**
  - `components/ui/badge.tsx`: refactorizado variante "success" de `bg-emerald-600 text-white` → `bg-success text-success-foreground` (usa tokens estáticos de `globals.css`).
  - `token-verification.tsx`:
    - Icono `ShieldCheck`: cambió de `text-green-600` (hardcodeado) → `text-success` (token).
    - Agregado enlace "Volver al inicio" (`<Button variant="ghost"><Link href="/">`) en la sección de resultado (solo visible cuando el certificado se carga exitosamente).
    - Badge de estado "issued" ya usa `variant="success"` (ahora con tokens).
  - `tests/unit/components/public/token-verification.test.tsx`: 4 tests rojo→verde:
    - Enlace "Volver al inicio" presente en resultado exitoso.
    - Icono ShieldCheck renderizado para estado válido.
    - Badge "success" para estado "issued".
    - Enlace NO presente cuando hay error.
- **Resultado:** frontend tests rojo→verde; colores dinámicos (verde se adapta al tema en dark mode, hardcodeado en light mode por ahora); `eslint`, `tsc --noEmit` OK.
- **Arquitectura:** tokens estáticos (`--success`) desacoplados de marca configurable (`--primary`); mejora UX con navegación clara de retorno.
- **Decisión:** el enlace "Volver al inicio" es un botón simple (no breadcrumb trail) porque `/` es la raíz pública y no hay jerarquía de navegación que mostrar (decisión confirmada con usuario en plan).
- **Commit:** `feat(iteration-31): public verification page polish with token colors (US-11, RF-24)`.

## Iteración 32 — Footer profesional de la búsqueda pública (cerrada)

- **Objetivo:** dar al footer de la página de búsqueda (`/`) una presentación profesional: identidad del sistema, navegación secundaria accesible, año dinámico y layout responsivo (RF-23, RN-23.7–23.9).
- **Spec:** `docs/spec/03-requirements.md` (RF-23, RN-23.7 a RN-23.9); tarea T-210 en `docs/spec/05-backlog.md`.
- **Red → Green:**
  - `tests/unit/components/public/Footer.test.tsx`: 3 tests nuevos escritos primero (landmark `contentinfo` con descripción, navegación etiquetada "Enlaces del pie de página" con "Buscar certificados" y "Acceso administrativo", año actual en el aviso de derechos). Fallaron como se esperaba; tras la implementación pasan (4/4).
- **Entregado (frontend):**
  - `components/public/footer.tsx`: `<footer>` con bloque de identidad, `<nav>` con enlaces, aviso de derechos con año dinámico; enlaces con área táctil ≥ 44px y foco visible.
  - `messages/es-PE.json`: namespace `Footer` ampliado (`brandName`, `description`, `navLabel`, `searchLink`, `copyright` con ICU `{year}`); se retira `rights`, que no tenía otros usos.
- **Resultado:** `vitest` 262/266 OK; los 4 fallos están en `tests/unit/app/admin/templates/[id]/page.test.tsx` (mock de `getTemplate` ausente), archivo con cambios previos sin commitear, no relacionado con el footer. `tsc --noEmit` y `eslint` OK.
- **Decisión:** el footer es compartido con `/verify/[token]`, así que ambas páginas públicas reciben la mejora (un solo componente, consistencia visual).
- **Commit:** pendiente de revisión por el usuario.

## Iteración 33 — Z-index de la tarjeta de búsqueda (cerrada)

- **Objetivo:** que la tarjeta del buscador por DNI quede por encima del hero y demás elementos de la página pública (RF-23, RN-23.10).
- **Causa:** la tarjeta se sube con `-mt-8` sobre el hero, pero no estaba posicionada; el hero (`relative`, anterior en el DOM) la cubría.
- **Red → Green:** `tests/unit/components/public/HomeSearch.test.tsx` (nuevo) exige `relative z-10` en el contenedor `-mt-8`. Primer intento de selector fallido por otra causa (`Card` no tiene `data-slot`), corregido antes de implementar; luego falló por la clase faltante, como se esperaba.
- **Entregado:** `components/public/home-search.tsx`: contenedor de la tarjeta con `relative z-10`.
- **Resultado:** tests de `HomeSearch` y `Footer` 5/5 OK; `tsc --noEmit` y `eslint` OK. Revisión visual en navegador pendiente.
- **Tarea:** T-211 en `docs/spec/05-backlog.md`.

## Corrección — Envío SMTP con credenciales guardadas (T-121)

- **Objetivo:** que la prueba SMTP y el envío de certificados usen las credenciales guardadas en `EmailSettings` (RF-22, RN-22.11), no la configuración global de Django (Mailhog).
- **Causa:** `EmailSettingsTestView` y `GmailSmtpSender` llamaban a `django.core.mail.send_mail`, que abre la conexión con `EMAIL_HOST`/`EMAIL_BACKEND` globales. Las credenciales se guardaban cifradas, pero nunca se usaban.
- **Red → Green:** `tests/integration/test_email_smtp_credentials.py` (2 tests nuevos) exige que `get_connection` reciba host, puerto, usuario, contraseña descifrada y TLS guardados. Fallaron con `AttributeError` antes del cambio.
- **Entregado:** `apps/infrastructure/email/smtp.py` (`build_smtp_connection`), usado por `email_settings.py` (prueba) y `gmail_sender.py` (certificados).
- **Resultado:** `tests/integration` y `tests/api`: los nuevos pasan. Fallan 2 tests de `tests/api` (`test_openapi_schema_is_valid`, `test_runtime_endpoints_match_official_contract`) por `apps/api/views/theme_settings.py` (anterior, sin relación con email). `lint-imports`: 4/4 contratos OK.
- **Tarea:** T-121 en `docs/spec/05-backlog.md`.

## Iteración 34 — Wiki LLM de la aplicación (cerrada)

- **Objetivo:** documentar toda la aplicación en una wiki navegable (`docs/wiki/`) para que leerla no obligue a abrir el código, cumpliendo SDD + TDD (RNF-45, T-214 y T-215).
- **Spec primero:** RNF-45 añadido a `docs/spec/03-requirements.md` con su métrica (cobertura de RF, RNF, INV, ADR, endpoints OpenAPI, rutas de frontend y modelos ORM; wikilinks válidos; frontmatter).
- **Rojo:** `backend/tests/unit/test_llm_wiki.py` (9 pruebas) y `frontend/tests/unit/wiki/routes.test.ts` (1 prueba) fallaron por la ausencia de la wiki. Se verificó con `docker compose run` del mismo comando que usa el Makefile.
- **Verde:** se escribieron 72 páginas: 15 fuentes, 24 conceptos, 22 entidades (20 modelos ORM y 2 actores) y 11 síntesis, más `CLAUDE.md`, `index.md` y `log.md`.
- **Hallazgos registrados** en `docs/wiki/wiki/sintesis/inconsistencias-detectadas.md`: access token de 15 min en ADR-010 frente a 30 min en `base.py`; RF-24, INV-13 y US-11 referenciados sin declarar; endpoints de tema fuera del OpenAPI; claves por defecto inseguras que `prod.py` no rechaza; S3 sin implementar; inmutabilidad de `AuditLog` sin verificar.
- **Resultado:** `test_llm_wiki.py` 9/9 OK; `frontend/tests/unit/wiki` 1/1 OK; `make verify` (equivalente): "80 requisitos, 80 con evidencia, 24 markers"; suite `tests/unit` 101 passed; `ruff check` OK sobre el archivo nuevo.
- **Tareas:** T-214 y T-215 en `docs/spec/05-backlog.md` (estado `done`).
- **Pendiente:** no se hizo commit; el usuario decide cuándo. Las decisiones de la sección de inconsistencias quedan abiertas.

## Iteración 35 — Identidad institucional y corrección del envío por promoción (parcial)

- **Origen:** solución ganadora del arena (`.arena/run-20261009-184808-s68185/r4/r4-m01.a003.solution.md`), aplicada tras aprobación del usuario.
- **Objetivo:** (1) configuración de propósito general: cualquier entidad configura nombre, autor del PDF y textos del correo desde la interfaz (RF-25, ADR-025); (2) corregir el envío de certificados a una promoción (RF-22, RF-03).
- **Diagnóstico (verificado por lectura):** el botón de envío no está montado en la página de la promoción; la cuota es por petición y no por ventana, y el límite diario nunca se aplica; un certificado ya enviado puede terminar como `error`; un PDF que no se puede leer sale sin adjunto y queda `sent`; `force` se lee con `bool()`; `Person.email` no se actualiza con el correo de la hoja.
- **Rojo primero:** 23 pruebas nuevas del backend fallaron por la razón indicada en su docstring (`backend/tests/integration/test_email_quota.py`, `backend/tests/api/test_send_emails_api.py`, `backend/tests/integration/test_person_upsert_email.py`, `backend/tests/unit/test_institution_identity.py`, entre otras).
- **Verde:** backend `pytest` sin los fallos preexistentes: solo fallan `test_openapi_schema_is_valid` y `test_runtime_endpoints_match_official_contract`, que ya fallaban antes por los endpoints de tema (iteración 34). `lint-imports` 4/4. `make verify`: 81 requisitos con evidencia. Frontend: `tsc` y `eslint` sin errores; Vitest 269 pasan.
- **Fallos preexistentes en frontend (no causados por esta iteración):** 4 pruebas de `TemplateVersionsPage` (ya documentadas en la iteración 32) y 1 de `EnrollmentDetailPage` (falla igual con la versión de `HEAD` de la página).
- **Desviaciones respecto a la solución:**
  - Identificadores de backlog renumerados: T-216 a T-224, porque T-210 a T-213 ya existían.
  - Se conservan las constantes `FIXED_CREATOR`, `FIXED_DATE` y `FIXED_PRODUCER` en `metadata.py` porque `test_render_determinism.py` las importa.
  - La prueba de la solución que parchea `StorageAdapter.get` se corrige para parchear `LocalFilesystemStorage.get` (la implementación real).
  - La prueba de agotamiento de cuota aceptaba cero registros, pero la solución registra `skipped` para los ya enviados; se acota a registros `sent`/`error`.
  - Se actualiza el hash de referencia del determinismo (`8a0c70d5…`) porque el autor por defecto cambia de "UNSCH" a "Certificate System" (RN-25.2).
  - El contrato OpenAPI oficial recibe `deferred`, `limit_window`, `retry_after`, `/institution-settings` y `/public/institution-settings`; `only_pending` se retira. Tipos regenerados con `npm run generate:types`.
  - Para la prueba de la interfaz del 429, la lógica se prueba sobre `rateLimitedBody` (exportada); la UI se prueba con la respuesta parcial resuelta, porque vitest reporta como no manejado el rechazo creado por el mock.
- **Migración:** `0014_institution_settings` (singleton `InstitutionSettings`).
- **Pendiente (T-222 y T-224):** nombre público en el pie y en el título; enlace en la barra lateral; aviso visible de cambio de correo en la importación de Excel.
- **Pendiente de confirmación:** dominio de envío diario de Gmail (se asume 500); `PUBLIC_BASE_URL` en producción; el contrato OpenAPI oficial ya fue modificado y debe revisarse en el commit.
- **Commit:** pendiente. Cambios sin commitear.

## Iteración 36 — Correo de certificado HTML, sin PDF adjunto (cerrada)

- **Pedido del usuario:** enviar solo el enlace (sin PDF, que demora el lote), con remitente profesional y un correo HTML con logo de la institución y botón.
- **Spec primero:** RN-22.5 cambia de "adjunta el PDF" a "no adjunta; enlace con botón" (coincide con ADR-020). RN-25.2: nuevo texto por defecto.
- **Rojo primero:** `backend/tests/unit/test_certificate_email_html.py` y `backend/tests/integration/test_email_html_send.py` (4 fallaban por la razón indicada).
- **Verde:** plantilla en dominio puro (`apps/domain/email/certificate_email.py`, escape de datos, color del tema validado), remitente con nombre de la entidad (`from_name`), HTML multiparte. Se retiran las pruebas de PDF adjunto y de PDF ilegible, que ya no aplican.
- **Verificación:** backend 434 pasan; los 2 fallos de OpenAPI son los preexistentes. Vista previa renderizada en navegador (captura revisada).
- **Decisión:** sin logo subido, la cabecera muestra el nombre de la entidad como texto; el SVG por defecto no lo muestran Gmail ni otros clientes.
- **Migraciones:** 0015 y 0016 (solo cambian el texto por defecto del cuerpo del correo).
- **Pendiente:** el logo del correo necesita una URL pública (`PUBLIC_BASE_URL`); en `localhost` los clientes de correo no lo cargan.

## Iteración 37 — Datos de contacto en el correo y vista previa (cerrada)

- **Pedido del usuario:** correo, teléfono, web y dirección de la institución en el pie del correo de certificado, y una vista previa del correo dentro de Identidad, tal como lo verá el participante.
- **Spec primero:** RN-25.12 (campos y validación), RN-25.13 (pie compartido por envío y vista previa), RN-25.14 (`POST /institution-settings/preview`, sin persistir ni enviar), RN-25.15 (tarjeta en `/admin/settings/institution`). Backlog T-226 a T-229.
- **Rojo primero:** `backend/tests/unit/test_institution_contact.py`, `backend/tests/api/test_institution_contact_api.py`, pruebas nuevas en `test_certificate_email_html.py` y `test_email_html_send.py`; `frontend/tests/unit/components/admin/settings/certificate-email-preview.test.tsx` y dos pruebas nuevas en `institution-page.test.tsx`. Todas fallaron por la razón esperada (campos, función o componente inexistente).
- **Verde:** validación en el dominio (`apps/domain/institution/identity.py`) con códigos `contact_email_invalid`, `contact_phone_invalid`, `website_invalid`, `address_too_long` y `contact_invalid_characters`. El pie se renderiza en `apps/domain/email/certificate_email.py` (`EmailContact`), con escape de datos y enlaces `mailto:` y web. Vista previa en `InstitutionSettingsService.preview`, que usa el mismo renderizador que el envío y datos de muestra. Componente `CertificateEmailPreview` con marco `sandbox=""` y pausa de 500 ms.
- **Verificación:** backend 464 pasan, 2 fallan (preexistentes: `test_openapi_schema_is_valid` y `test_runtime_endpoints_match_official_contract`, por los endpoints de tema ausentes del contrato). `lint-imports` 4/4. Frontend: `tsc` sin errores, `eslint` 0 errores, Vitest 277 pasan y 5 fallan (los preexistentes de `TemplateVersionsPage` y `EnrollmentDetailPage`). Navegador (Playwright, script temporal eliminado): el correo, la web y la dirección aparecen en la vista previa; una web sin `https://` muestra el mensaje de error.
- **Migración:** `0017_institution_contact` (cuatro campos de texto opcionales). En la base de desarrollo se aplicó con `manage.py migrate`; sin ello `GET /institution-settings` devuelve 500.
- **Desviaciones:**
  - La vista previa usa `POST` con el borrador del formulario, no `GET` con los datos guardados, para mostrar lo que el usuario está editando sin guardar (RN-25.14).
  - El marco de la vista previa tiene 640 px de alto; el pie queda parcialmente visible hasta hacer scroll dentro del marco.
- **Commit:** pendiente. Cambios sin commitear.

## Iteración 38 — Formato del correo y vista previa (cerrada)

- **Pedido del usuario:** mejorar la vista previa y el formato de envío del correo.
- **Interpretación tomada:** formato del envío = la parte de texto del mismo mensaje (hoy repetía solo el cuerpo, sin contacto ni enlace etiquetado) y la plantilla HTML (responsive, etiquetas, preheader); vista previa = selector Escritorio/Móvil y marco más alto.
- **Spec primero:** RN-25.16 (dos partes con el mismo contenido, texto sin marcado), RN-25.17 (plantilla responsive con datos etiquetados y preheader), RN-25.18 (selector de vista y altura). Backlog T-230 a T-233.
- **Rojo primero:** `backend/tests/unit/test_certificate_email_text.py` (nuevo), pruebas nuevas en `test_certificate_email_html.py` y `test_email_html_send.py`, y la prueba de selector de vista en `certificate-email-preview.test.tsx`. Fallaron por la razón esperada.
- **Verde:** `build_certificate_email_text` y plantilla HTML revisada en `apps/domain/email/certificate_email.py` (etiquetas compartidas en `_contact_fields`); el envío usa la parte de texto nueva (`apps/application/email_sending/service.py`); selector Escritorio (560 px) / Móvil (390 px) en el componente de vista previa.
- **Corrección de una prueba previa:** `test_email_configured_identity.py` exigía que el texto empezara con el cuerpo configurado y terminara en el enlace. Ahora comprueba que el cuerpo configurado y el enlace están presentes, porque la parte de texto añade saludo, enlace etiquetado y pie.
- **Verificación:** backend 473 pasan, 2 fallan (preexistentes de OpenAPI por los endpoints de tema). `lint-imports` 4/4. Ruff limpio en los archivos cambiados. Frontend: `tsc` sin errores; ESLint 0 errores; Vitest 277 pasan, 5 preexistentes fallan, y el dashboard (`page.test.tsx`) hace timeout de 5 s solo en la suite completa (pasa aislado).
- **Navegador:** capturas de escritorio y móvil revisadas (script temporal eliminado).
- **Pendiente:** el cuerpo configurado en la base de desarrollo empieza con "El {entity_name}…", lo que produce "El CENTRO DE…". Conviene reescribirlo en Identidad. Si el cuerpo ya incluye el saludo "Hola {full_name}", el correo lo repite porque el saludo se añade también; hoy se mantiene así.
- **Commit:** pendiente. Cambios sin commitear.

## Convenciones de actualización

1. Al cerrar una tarea, su estado pasa a `done` en el backlog de inmediato.
2. Al cerrar una iteración, se actualiza la tabla de progreso global del
   backlog y se añade una sección aquí con objetivo, entregado, resultado y
   commit.
3. Las decisiones arquitectónicas se registran como ADR; las deuda técnica
   se anota como `TODO(iter-N)` en el código y en este registro.

## Iteración: Despliegue de producción bajo path `/cert` (Docker)

- **Objetivo:** servir la app en `simalab.unsch.edu.pe/cert` detrás del nginx
  público ya existente, con todo el stack en contenedores y sin valores
  hardcodeados.
- **Entregado:**
  - Frontend: `basePath` y `NEXT_PUBLIC_API_URL` derivados de `APP_BASE_PATH`
    (`frontend/next.config.ts`); `apiBaseUrl()` centraliza la URL del API
    (`frontend/lib/config.ts`), eliminando `/api/v1` hardcodeado en theme, login,
    branding, certificados y cliente HTTP.
  - Backend: `NUM_PROXIES` (por defecto `0`, no confía en `X-Forwarded-For`);
    `prod.py` falla al arrancar si faltan `SECRET_KEY`, `JWT_SIGNING_KEY` o
    `DJANGO_FERNET_KEY`; gunicorn en `backend/Dockerfile.prod`.
  - Despliegue: `docker-compose.prod.yml`, `frontend/Dockerfile.prod`,
    `deploy/nginx/templates/cert.conf.template` (nginx en Docker),
    `deploy/edge/cert.location.conf.example`, `.env.prod.example`, targets
    `prod-*` en el Makefile y runbook en `docs/deploy/produccion.md`.
- **Tests:**
  - Frontend: `tests/unit/lib/config.test.ts`, `tests/unit/lib/api/resources/theme.test.ts`.
  - Backend: `tests/unit/test_client_ip.py`, `tests/unit/test_prod_settings.py`
    (arranque rechazado sin secretos).
- **Verificación ejecutada (Docker Desktop, contenedores):**
  - Frontend: tests nuevos (`config`, `theme`) 3/3 pasan. Suite completa: 280 pasan, 6 fallan en 3 archivos preexistentes (`enrollments/[id]` por texto duplicado, `templates/[id]` por mock sin `getTemplate`, `wiki/routes` por timeout de 5 s bajo carga; pasa aislado). `type-check` sin errores. ESLint limpio en los archivos tocados.
  - Backend: `pytest` 479 pasan, 2 fallan por el contrato OpenAPI de `theme-settings` (preexistente). `lint-imports` 4/4. Ruff: 9 hallazgos en archivos no tocados por esta iteración.
  - Producción: imágenes `cert_backend:prod` y `cert_frontend:prod` construidas; migraciones aplicadas; stack arriba (postgres y redis healthy). Rutas vía nginx: `/cert`, `/cert/login`, `/cert/api/v1/public/theme-settings` y su logo responden 200; `/api/v1` sin base path responde 404. `client_ip` con `NUM_PROXIES=2` devuelve la IP del cliente, no la falsificada.
- **Correcciones encontradas al verificar:**
  - `pip install .` omitía `branding/default_logo.svg` (logo 500). Se copia el código fuente y `PYTHONPATH=/app`.
  - `location = /cert` redirigía a `/cert/` y Next volvía a `/cert` (bucle). Se usa prefijo sin redirección, en la plantilla de nginx y en el snippet del edge.
  - `npm ci` en build fallaba por el proxy de Docker Desktop (EIDLETIMEOUT). Se reduce `--maxsockets=4` y se añaden reintentos.
  - La prueba `test_prod_refuses_to_start_without_required_secret` tenía el `import` fuera de `pytest.raises`.
- **Decisión:** TLS lo termina el edge público (confirmado por el responsable). La app confía en `X-Forwarded-Proto`; `prod.py` activa cookies `Secure`, HSTS y `SECURE_SSL_REDIRECT`.
- **Commit:** ver `git log` (commits `feat(deploy)` y siguientes de esta iteración).

## Iteración: Cierre de despliegue (verificación final y commits)

- **Objetivo:** dejar el repositorio verificado y listo para `make prod-deploy` en el servidor.
- **Correcciones:**
  - Frontend: los 5 tests fallidos eran de los propios tests (mock sin `getTemplate` en `templates/[id]`; aserción ambigua por el nombre repetido en el breadcrumb de `enrollments/[id]`). Lint: 2 errores `no-explicit-any` en `vitest.setup.ts`, corregidos sin cambiar el comportamiento del mock.
  - Backend: `drf-spectacular` fallaba con `--fail-on-warn` por vistas `APIView` sin serializer; se anotan con `extend_schema` (`theme_settings.py`, `institution_settings.py`). El contrato oficial `docs/api/openapi.yaml` no tenía `theme-settings`; se añaden sus paths y schemas (`ThemeSettings`, `ThemeSettingsWrite`).
  - `ruff`: 9 hallazgos corregidos (imports, f-strings sin placeholders).
  - Eliminado `backend/set_admin_password.py`: fijaba `admin123` en código, no se usaba y no entra en la imagen de producción.
- **Numeración:** los bullets de despliegue de la sección "Despliegue de producción" se numeraban T-130..T-133, IDs ya usados en la tabla del editor. Se reasignaron a T-234..T-237.
- **Verificación final (Docker, contenedores de desarrollo):**
  - Backend: `pytest` 481 pasan, cobertura 92% (mínimo 85%). `ruff check` limpio. `lint-imports` 4/4. `spectacular --validate --fail-on-warn` OK.
  - Frontend: `vitest` 286/286 pasan (75 archivos). `tsc --noEmit` OK. `eslint` 0 errores (8 warnings). `next build` OK.
- **Fuera de alcance en esta iteración:** despliegue real en el servidor (requiere `.env.prod` con secretos del operador).
- **Limpieza:** `frontend_tests.log` (log generado) se quita del control de versiones. `.claude/settings.local.json` y `.arena/` no se commitean.

## Iteración: Login y cabeceras bajo `/cert` (T-238, T-239)

- **Origen:** prueba E2E con Playwright contra el stack `:prod` detrás de un edge TLS local (`https://localhost:8443/cert`).
- **Hallazgos:**
  - T-238: las cookies `access_token`/`refresh_token` tenían `path=/api` y `/api/v1/auth` fijos. Bajo `/cert` el navegador no las enviaba a `/cert/api/v1/*`: `auth/me` devolvía 401 y el login fallaba para todos.
  - T-239: las páginas HTML (servidas por Next, no por Django) no llevaban `X-Content-Type-Options`, `X-Frame-Options` ni `Referrer-Policy`.
- **Spec:** `03-requirements.md` (RNF-23: path de cookies con `APP_BASE_PATH`; RNF-35: cabeceras del HTML en `next.config.ts`).
- **Tests (rojo → verde):** `tests/api/test_auth.py` (3 tests nuevos de path de cookies; 2 en rojo antes del fix), `frontend/tests/unit/lib/security-headers.test.ts` (rojo: módulo inexistente).
- **Implementación:** `APP_BASE_PATH` en `config/settings/base.py`; `_cookie_paths()` en `apps/api/views/auth.py`; `frontend/lib/security-headers.ts` conectado en `next.config.ts` (HSTS solo en build de producción).
- **Verificación (Docker):**
  - Backend: `pytest` 484/484, cobertura 92%. `ruff` limpio. `lint-imports` 4/4.
  - Corrección: `test_llm_wiki.py::test_requirements_when_built_are_referenced_in_wiki` esperaba 69 requisitos; la spec tiene 70 desde que RF-24 se declaró en `84b6baa`. Se actualiza el conteo (la wiki ya mencionaba RF-24).
  - Frontend: `vitest` 288/288. `tsc --noEmit` OK. `eslint` OK en los archivos tocados.
  - Producción: imágenes reconstruidas; Playwright 6/6 (home, login, verificación, cabeceras, login por formulario y recorrido de 10 rutas admin sin 401 ni 5xx).
- **Pendiente:** CSP estricta (RNF-35). El suite `frontend/tests/e2e` asume raíz y `localhost:3000`; no corre contra `/cert`.

## Iteración: assets y URLs bajo `/cert` (T-240)

- **Origen:** reporte del usuario: el PDF no cargaba en el editor de plantillas del stack `:prod`. Los logs del edge mostraban `GET /pdf.worker.min.mjs` → 404 (pedido en la raíz, sin `/cert`).
- **Hallazgos (misma causa: rutas fijas a la raíz que Next no reescribe):**
  - Worker de pdf.js en `pdf-canvas.tsx` (editor) y `pdf-viewer-dialog.tsx` (visor): el PDF no se renderizaba.
  - Logo de respaldo `/logo.svg` en `admin-shell.tsx` y `home-search.tsx`.
  - `app/verify/route.ts` redirigía con `new URL("/", request.url)`: tras el proxy devolvía `Location: https://0.0.0.0:3000/` (host interno del contenedor).
  - URLs usadas directamente por el navegador: `assetContentUrl` (imágenes del editor, 404 detectado con Playwright), `enrollmentErrorsCsvUrl` y `enrollmentTemplateUrl` (descargas).
- **Spec:** `03-requirements.md` RNF-42 (worker bajo `APP_BASE_PATH`); backlog T-240.
- **Tests (rojo → verde):** `config.test.ts` (`withBasePath`), `pdf-canvas.test.tsx` y `PdfViewerDialog.test.tsx` (worker bajo `/cert`), `app/verify/route.test.ts` (redirección relativa `/cert`), `extra-resources.test.ts` (3 URLs directas bajo `/cert`). Todos en rojo antes del fix.
- **Implementación:** `withBasePath()` en `lib/config.ts` (base path derivado de `NEXT_PUBLIC_API_URL`); las URLs directas usan `apiBaseUrl()`; `/verify` responde 301 con `Location` relativa.
- **Fuera de alcance:** el backend también devuelve URLs sin base path (`AssetRead.url`, `Location` de enrollment, `logo_url` del tema). El frontend no usa las dos primeras y `logo_url` ya se resuelve bien; cambiarlas podría duplicar el prefijo. Indicador de zoom del editor muestra "1%" (cosmético, no investigado).
- **Verificación (Docker):** `vitest` 296/296; `tsc --noEmit` OK; `eslint` OK en archivos tocados. Producción: imagen del frontend reconstruida; Playwright 8/8 (incluye editor con PDF real renderizado, worker 200, sin recursos 404, y `/cert/verify` → `/cert`).

## Iteración: UX del editor — eliminar, tooltips y QR propio (T-241, T-242, T-243)

- **Origen:** observaciones del usuario sobre el editor de plantillas: (1) "los objetos no se pueden eliminar", (2) la vista previa no muestra el QR, (3) los íconos no explican qué hacen.
- **Diagnóstico (Playwright, stack `:prod`):** el borrado sí funcionaba (papelera de la barra y tecla Supr, persistido al guardar con `DELETE 204`), pero no era descubrible: exigía seleccionar antes en el lienzo, la papelera no tenía tooltip y el panel "Objetos" no tenía botón de eliminar. El backend excluía el QR de la vista previa a propósito, y el editor trataba el QR como una imagen sin archivo ("IMG").
- **Incidente:** la reproducción del borrado se hizo sobre la plantilla del usuario ("test" v1) y eliminó sus 2 placements (firma y QR). Las pruebas siguientes usan plantillas propias creadas por el test ("Prueba E2E …").
- **Spec:** RF-06 (RN-06.11 eliminar por objeto, RN-06.12 tooltips, RN-06.13 QR como tipo propio) y RF-18 (RN-18.2 QR simulado en la vista previa); backlog T-241..T-243. Contrato: `ImagePlacementRead.asset_kind` (solo lectura) en `docs/api/openapi.yaml`; `lib/types.d.ts` regenerado.
- **Tests (rojo → verde):** backend `test_placements_list_exposes_asset_kind_for_image_placements` y `test_preview_draws_simulated_qr_in_qr_placement`; frontend `placement-kinds.test.ts` (strategy y geometría del QR), `payloads.test.ts` (qr ↔ image), `ObjectsPanel.test.tsx` (Eliminar por objeto, deshabilitado si está publicada, tooltips, etiqueta QR), `editor-toolbar.test.tsx` (tooltip por botón), `AssetPalette.test.tsx` (QR cuadrado, tooltip de subir), `format-panel.test.tsx` (lado en cm, cuadrado, aviso < 2 cm). 11 en rojo antes de implementar; el test de "no duplicar QR" ya pasaba y queda como protección.
- **Implementación:** strategy `lib/editor/placement-kinds.ts` (`behaviorOf`: etiqueta, duplicable, proporción fija, tipo persistido) usada por store, toolbar, payloads, save-button y panel Objetos; `components/ui/icon-button.tsx` (tooltip sin dependencias nuevas); `QrPropertiesPanel` (lado y posición en cm); QR simulado en el lienzo (`public/qr-placeholder.svg`) con `keepRatio`; backend: `asset_kind` en el serializer y `TemplateVersionService.preview` inyecta un QR con `QrGenerator` + `inject_qr` y la URL `{PUBLIC_BASE_URL}/verify/VISTA-PREVIA`.
- **Verificación (Docker):** backend `pytest` 486/486, cobertura 92%, `ruff` limpio, `lint-imports` 4/4, `spectacular --validate --fail-on-warn` OK. Frontend `vitest` 317/317, `tsc` OK, `eslint` OK. Producción: imágenes reconstruidas; Playwright 8/8 (smoke) + 1/1 (editor: QR propio, tooltip visible, eliminar desde Objetos, vista previa con imagen QR, QR reconocido tras recargar).
- **Pendiente:** `make api-diff` reporta 190 errores de deriva entre `openapi.yaml` y el schema runtime en endpoints no tocados (assets, audit-logs…); es igual con el contrato anterior, `asset_kind` no agrega ninguno. Propiedades persistidas del QR (colores, corrección de errores) requieren cambio de modelo: fuera de alcance. `diffPlacements` no compara `rotation` (un giro sin mover no se guarda): no investigado.

## Iteración 39: Cola de emisión y caché de verificación (T-244, spec)

- **Origen:** pedido del usuario: evitar que los usuarios saturen el servidor; que lo que se pueda leer de caché se lea de caché y solo se renueve cuando el administrador hace cambios; evaluar una cola (Kafka) para descargas y Rust para acelerar.
- **Análisis (código, 2026-12-08):**
  - Los PDFs se generan una sola vez al emitir y se guardan en el storage; la descarga solo lee el archivo (~9 KB promedio sobre 200 PDFs). Redis no cacheaba nada de la verificación: solo se usaba para el rate limiting.
  - El riesgo real de saturación es `issue_batch`, que emite todo el lote dentro de la request (bloquea un worker de gunicorn y choca con el timeout de 120 s de nginx).
  - Kafka descartado: la arquitectura (ADR-008) define Celery con Redis, y una descarga no se puede encolar. Rust descartado: el trabajo pesado ya corre en librerías compiladas (`cryptography` en Rust; Pillow, psycopg y hashlib en C).
  - PDFs en Redis descartado (duplica el storage y se pierde al reiniciar). Caché HTTP compartido de `/public/*` descartado (salta la auditoría RNF-25 y `scan_count`).
- **Spec:** `03-requirements.md`: RN-09.12..RN-09.17 (emisión asíncrona por umbral, avance en `GET /enrollments/{id}`, reanudación, reintentos, UI), RN-11.11..RN-11.14 y RN-12.7 (caché de verificación con clave HMAC, invalidación por generación tras cambios del admin, auditoría y throttles siempre por request, fail-open), RN-15.6..RN-15.7 (`ETag`/`304`, PDFs fuera de Redis), RNF-02 (tácticas). Sin IDs de requisito nuevos (se mantienen 70).
- **Decisión:** ADR-026; ADR-008 marcado como activado y precisado (sin endpoint de tareas ni tabla `IssuanceTask`: el avance durable ya está en `Enrollment`/`PersonEnrollment`).
- **Docs derivados:** checklist de `04-performance.md`, backlog T-244..T-253, matriz (RNF-01, RNF-02, RNF-15), wiki (`fuentes/adr-indice`, `index.md`, `log.md`) y conteo de ADR en `test_llm_wiki.py` (25 → 26).
- **Siguiente paso:** tests en rojo de T-245 (`ETag`/`304`), luego T-246..T-248 (caché) y T-249..T-251 (Celery).

## Iteración 39 (cont.): `ETag`/`304` y caché de verificación (T-245..T-248)

- **Revisión experta (agente revisor, solo lectura):** veredicto "aprobar con cambios". Se aplicaron antes de implementar el caché:
  - Generación **aleatoria** (no contador): un `INCR` perdido o una clave expulsada no resucita entradas viejas.
  - La generación se lee **antes** de consultar PostgreSQL (`get_or_load`), así que no hay carrera con un commit concurrente.
  - La invalidación se reintenta 3 veces; si falla, se registra como `ERROR`.
  - TTL de 1 h para positivos y 5 min para negativos, para acotar memoria ante enumeración.
  - HMAC con clave derivada.
  - Comparación débil `W/` en `If-None-Match`.
  - `Cache-Control` documentado en OpenAPI.
  - Deudas registradas en la spec: clave del throttle por DNI en claro (RN-11.3) y tiempo constante sin implementar (RN-11.5, RN-12.5).
  - Hallazgos de Celery llevados a la spec (RN-09.13, RN-09.16, RN-09.17): bloqueo y nueva verificación por fila, errores de infraestructura propagados, lock por promoción, `visibility_timeout` explícito, detección de lote detenido.
- **Tests (rojo → verde):**
  - `tests/api/test_download_etag.py` (14): ETag fuerte, `304` sin leer el storage, `304` que cuenta escaneo y audita, `W/`, listas, `*`, revocado, `410` con ETag, sin hash.
  - `tests/unit/test_verification_cache_adapter.py` (11): puerto, HMAC, generación aleatoria, generación perdida, carrera durante la carga, TTL negativo, fail-open, `ERROR` al no poder invalidar.
  - `tests/integration/test_verification_cache.py` (16): sin `SELECT` en acierto (DNI, token, documento, negativos), auditoría y `scan_count` por request, expiración evaluada sobre el dato cacheado. Invalidación tras commit en revocación (DNI y token), certificado nuevo, renombre de tipo y re-render; sin invalidación antes del commit ni por `scan_count`; fail-open.
- **Implementación:**
  - `apps/api/pdf_download.py`.
  - `apps/domain/cache/` (puerto `VerificationCache`, `NullVerificationCache`).
  - `apps/infrastructure/cache/` (`RedisVerificationCache`, señales `post_save`/`post_delete` → `on_commit`).
  - `VerificationService` con `get_or_load`.
  - Settings `VERIFICATION_CACHE_TTL` (3600) y `VERIFICATION_CACHE_NEGATIVE_TTL` (300).
  - `CertificateDocument.pdf_sha256`.
  - Fakes de `test_verification_service.py` completados con `id`, `pdf_uri` y `pdf_sha256` (contrato del modelo) y caché nulo inyectado.
- **Verificación (Docker, stack dev):** `pytest` 527/527; `ruff` limpio; `lint-imports` 4/4; `spectacular --validate --fail-on-warn` OK.
- **Pendiente:** T-249..T-253 (Celery, UI de progreso, operación con `maxmemory volatile-lru` y worker obligatorio, verificación de punta a punta).

## Iteración 39 (cierre): emisión asíncrona con Celery (T-249..T-254)

- **Origen:** pedido del usuario: que las descargas y la emisión no saturen el servidor. Continuación de T-244..T-248 (caché y `ETag`).
- **Spec (RN-09.12..RN-09.17, ADR-026):** lotes con más de `ISSUANCE_ASYNC_THRESHOLD` filas pendientes responden `202`; la tarea emite una transacción por fila con bloqueo y nueva verificación; errores de dominio aislados por fila, errores de infraestructura propagados para reintento (máx. 3, backoff); reanudar sobre `issuing`; el avance se lee de `GET /enrollments/{id}`. Detección de lote detenido **del cliente** (2 min sin avance), sin columna ni migración: reanudar es idempotente.
- **Tests (rojo → verde):**
  - `tests/integration/test_issuance_async.py` (14): sincrónico/asíncrono por umbral, encolado solo tras commit, guards, reanudar, procesamiento por fila, no duplica al repetir, fila emitida entretanto se omite sin `error`, error de fila aislado, fallo de infraestructura propaga y conserva el avance, reintento completa.
  - `tests/integration/test_issuance_task.py` (8): resumen, bloqueo por promoción (se libera, no pisa el de otra corrida, se libera ante error), `acks_late`/reintentos/backoff, `visibility_timeout` explícito, adaptador de cola, registro.
  - `tests/api/test_issue_async.py` (6): `202` con `Location`, encolado tras commit, `200` sincrónico, reanudar, `409` en borrador, progreso en el detalle.
  - `frontend/tests/unit/components/admin/enrollments/IssuePanel.test.tsx` (+7): progreso y barra accesible, sondeo cada 3 s y su parada, "Emisión completada.", "parece detenida" + Reanudar, reinicio de la espera con avance.
- **Implementación:**
  - Puertos `apps/domain/queue/` (`IssuanceQueue`) y `UnitOfWork.on_commit`; `PersonEnrollmentRepository.get_for_update`.
  - `IssuanceService.request_issue` y `process_enrollment`.
  - `apps/infrastructure/celery/{tasks,queue}.py`.
  - Registro de `issuance_queue`, `issuance_async_threshold` e `infrastructure_errors` en `InfrastructureConfig.ready`.
  - Vista `issue` con `200`/`202`.
  - Settings `ISSUANCE_ASYNC_THRESHOLD`, `ISSUANCE_TASK_MAX_SECONDS`, `CELERY_BROKER_TRANSPORT_OPTIONS`.
  - UI `IssuePanel` y mensajes.
  - OpenAPI (`202`, `IssueAccepted`) y `lib/types.d.ts` regenerado.
- **Operación (T-252):** worker obligatorio (se quitó el perfil `celery` en dev y prod; `make up`, `make prod-up` y `make prod-deploy` lo arrancan); Redis de producción con `maxmemory` y `volatile-lru`; variables en `.env.prod.example` y `.env.example`; `docs/deploy/produccion.md`.
- **Defecto hallado solo al ejecutar el worker real (T-254):** `redis>=5.0,<6` (redis-py 5.3.1) hacía que `kombu` fallara con `VersionMismatch` y el worker nunca arrancaba (ni dev ni prod). Los tests no lo detectan porque corren con `CELERY_TASK_ALWAYS_EAGER`. Pin a `redis>=6.1,<7` (instalado 6.4.0, celery 5.7.0); suite completa en verde con la versión nueva.
- **Verificación (stack dev, worker real, Redis real):**
  - Lote de 120 participantes: `POST /issue` → `202` con `Location`; el avance subió 0 → 38 → 77 → 117 → 120 y la promoción terminó en `issued` sin errores.
  - Descarga pública: `200` (12 KB) con `ETag` y `Cache-Control: private, no-cache`; con `If-None-Match` → `304` de 0 bytes.
  - Caché: consulta por DNI cacheada y, tras revocar el certificado, la misma consulta y la de token devuelven `revoked` de inmediato. Las claves de Redis no contienen el DNI.
  - Datos de prueba borrados (certificados, participantes, promoción y 120 PDFs). Quedan el tipo "E2E Async" con su plantilla publicada (inmutable) y filas de auditoría (inmutables).
- **Pendiente / deuda:**
  - Sin test de carga de 1.000 filas ni benchmark de 1/2/4 workers (RNF-01, RNF-15).
  - Sin Playwright de la pantalla de emisión en `:prod`.
  - Clave del throttle por DNI en claro, y tiempo constante (RN-11.5, RN-12.5) sin implementar.
  - `make prod-up` no se probó: el stack `:prod` local sigue detenido; debe reconstruirse (`make prod-build`) para incluir `redis>=6.1`.

## Iteración 40: nombre de la entidad en pie y título (T-222, T-255)

- **Spec:** RN-25.19 (pie y título), RN-25.20 (enlace "Identidad"), RN-25.21 (consultas del servidor).
- **Defecto hallado (T-255):** el layout pedía el tema desde el servidor con una ruta relativa; el `fetch` fallaba en silencio y se usaba siempre el color por defecto.
- **Tests (rojo → verde):** `server-api.test.ts`, `layout.test.tsx` (reescrito: el anterior solo probaba el mock), `Footer.test.tsx`, `admin-nav.test.tsx`.
- **Implementación:** `lib/public/server-api.ts`, `generateMetadata`, `Footer`, ítem de navegación.
- **Verificación (stack dev):** `vitest` 330/330, `tsc` y `eslint` sin errores; la home responde con el nombre configurado en `<title>` y `--primary` configurado.

## Iteración 41: aviso de cambio de correo en la carga Excel (T-224)

- **Spec:** RN-04.12. La lista viaja en la respuesta de la carga (`email_changes`) en lugar de consultar la auditoría: es el mismo hecho y no necesita otro endpoint.
- **Tests (rojo → verde):** integración (cambio, correo igual, archivo repetido), API y formulario.
- **Implementación:** `EmailChange` en `IngestionReport`, vista de carga, contrato OpenAPI, `types.d.ts` y aviso en `ExcelUploadForm`.
- **Verificación (Docker):** suite backend en verde, `ruff`, `lint-imports` 4/4, schema válido; `vitest` 331/331 y `tsc` sin errores.

## Iteración 42: el editor no guardaba algunos cambios (T-256)

- **Defecto:** `diffPlacements` no comparaba `rotation`, `only_if_presigned_false`, `asset_id` ni `field_definition_id`.
- **Spec:** RN-06.14. **Tests:** 4 casos en rojo en `diff.test.ts`, luego verdes.
- **Verificación (Docker):** `vitest` 336/336 y `tsc` sin errores. El backend ya aplicaba esos campos en el `PATCH`.

## Iteración 43: endurecimiento de la verificación pública (T-257)

- **Spec:** RN-11.3 (HMAC) y RN-11.5 / RN-12.5 (duración mínima).
- **Tests (rojo → verde):** `tests/api/test_public_hardening.py`.
- **Implementación:** `salted_hmac` en `PublicDniThrottle`, `MinimumResponseTimeMixin` en las tres vistas públicas.
- **Costo conocido:** con gunicorn síncrono, la espera ocupa un worker: con 100 ms el techo es de unas 10 consultas públicas por segundo por worker. Ajustable o desactivable por variable.
- **Verificación (Docker):** suite backend en verde, `ruff`, `lint-imports` 4/4.

## Iteración 44: CSP, E2E bajo /cert y pantalla de emisión (T-258..T-260)

- **CSP (T-258):** `lib/csp.ts` + `middleware.ts`, nonce por petición. Tests `csp.test.ts` (rojo → verde).
- **E2E (T-259):** rutas relativas a `PLAYWRIGHT_BASE_URL`; toda prueba falla ante una violación de CSP. Había pruebas desactualizadas (código de tipo autogenerado, selectores ambiguos, punto de arrastre fuera de la ventana, escritura antes de cargar el formulario).
- **Defecto hallado por el E2E (T-260):** cada sondeo desmontaba `IssuePanel`; no se veía "Emisión completada." y la detección de lote detenido no podía dispararse. Además un lote que terminaba antes del primer sondeo no se confirmaba. Dos tests unitarios en rojo y luego en verde.
- **Verificación (producción local reconstruida, base aislada `cert_e2e`, worker real, `ISSUANCE_ASYNC_THRESHOLD=2`):** Playwright 34/34 bajo `https://localhost:8443/cert`; `vitest` 341/341.

## Iteración 45: auditoría inmutable y rendimiento (T-261, T-262)

- **Spec:** INV-13 e INV-14, US-11 y US-12.
- **Auditoría (rojo → verde):** `test_audit_log_immutable.py`; migración `0018_auditlog_immutable`. Suite backend en verde, `verify_traceability` 84/84.
- **Rendimiento** (producción local, 12 CPU y 8 GB en Docker, base aislada, plantilla mínima de una página con un texto y el QR):

| Workers | Lotes x filas | Tiempo | Certificados/s |
|---|---|---|---|
| 1 | 1 x 1.000 | 58 s | 17,2 |
| 1 | 4 x 1.250 | 257 s | 19,5 |
| 2 | 4 x 1.250 | 142 s | 35,1 |
| 4 | 4 x 1.250 | 87 s | 57,3 |

- **RNF-01:** cumple (58 s frente a 10 min). Una plantilla real con imágenes grandes será más lenta.
- **RNF-15:** escala 1,8x con 2 workers y 2,9x con 4; no es lineal con 4. Cada promoción es una sola tarea: más workers aceleran varias promociones a la vez, no un lote único.

## Iteración 46: sesión de 12 horas revocable (T-263)

- **Pedido del usuario:** access de 30 min, sesión de 12 h y que tras cerrar sesión el token anterior no sirva.
- **Hallado:** el logout solo invalidaba el refresh (el access copiado seguía valiendo), rotar extendía el plazo, no había detección de reuso y el panel no renovaba.
- **Spec:** RF-19 (RN-19.1, 19.2, 19.4..19.6, 19.11) y ADR-010 actualizado.
- **Tests (rojo → verde):** `test_auth_session.py` (11), `session.test.ts`, `auth.test.tsx`.
- **Implementación:** claim `sid`, tabla `revoked_session` (0019), `apps/api/tokens.py`, `lib/session.ts`.
- **Efecto al desplegar:** las sesiones abiertas se cierran una vez (sus tokens no tienen `sid`). Requiere migrar.
- **Verificación (Docker):** suite backend en verde, `lint-imports` 4/4; `vitest` 351/351 y `tsc`. Sin prueba en navegador contra el stack real.

## Iteración 47: instalación manual con imágenes precompiladas (T-264)

- **Pedido del usuario:** subir la app ya compilada, sin Git, y un script bash que genere los secretos y la configuración.
- **Spec:** `docs/deploy/produccion.md`, sección "Instalación manual".
- **Tests (rojo → verde):** `test_install_script.py` (8), con un `docker` simulado.
- **Implementación:** `deploy/instalar.sh`.
- **Verificación (Docker):** 8/8, `ruff`, y el bloque generado pasa `nginx -t` (1.27). Pendiente la ejecución real en el servidor.
- **Limitación:** las pruebas se omiten si `deploy/` no está montado, como ocurre en `make test`.

## Iteración 48: firma digital con DNIe (T-265, spec cerrada)

- **Pedido del usuario:** firmar los certificados emitidos con el DNI electrónico y un lector de tarjetas, desde cualquier equipo, con validez legal y conviviendo con el sello visual como respaldo.
- **Hallado en las fotos:** lector USB PC/SC (CCID, ISO 7816 T=0/T=1), compatible con Windows, Linux y macOS. No se identificó marca ni modelo.
- **Decisión:** agente local con PC/SC y PAdES en dos fases (ADR-027, propuesto). La clave nunca sale del chip y Docker no ve el lector, por eso hace falta el agente.
- **Spec:** RF-26, RNF-46, INV-15, INV-16, US-13/UC-11 y ADR-027. Se retiran WON'T-03 y WON'T-04.
- **Tests:** ninguno todavía; el siguiente paso es la prueba de concepto manual T-266, que cierra las preguntas abiertas (PIN por firma o por sesión, raíces RENIEC, OCSP/CRL, TSA).
- **Verificación:** solo documentación; no se tocó código ni se ejecutó nada.

- **T-266 (parcial, 2026-12-13, lector real):** detectado el lector Alcorlink USB (058F:9540) y la tarjeta (T=1, APDU extendidas). Lo hice en el host con PowerShell y `winscard.dll`, solo lectura, sin PIN ni firma, con autorización del usuario (excepción puntual a "todo en Docker"; scripts en el scratchpad de la sesión, fuera del repo). La tarjeta responde a eMRTD y no a PKCS#15 ni IAS-ECC; no hay software de RENIEC instalado. Sin la aplicación de firma no se pudo leer el certificado. Detalle en ADR-027.
- **Varias firmas:** el usuario pidió 1 o más firmas por certificado. Fijé el rango 1 a 4 (RN-26.16..RN-26.21, T-277): secuencial, estado `partially_signed`, tope por espacio visual y logística de firmantes.
- **T-266 (ReFirma, 2026-12-13):** la tarjeta es un DNIe 3.0 y el usuario tiene ReFirma PDF 1.6. ReFirma usa código propio para la tarjeta (sin PKCS#11) y no tiene integración web, pero sí firma por lotes de carpetas. Confianza: TSL de INDECOPI y CRL de RENIEC. Decisión: el canal asistido con ReFirma (T-278) pasa a ser el primero; el agente local (T-273) queda bloqueado hasta tener documentación de RENIEC, sin ingeniería inversa. Falta firmar un PDF de prueba y analizarlo.
- **T-266 (análisis del PDF firmado, 2026-12-13):** firma `ETSI.CAdES.detached`, SHA-256/RSA-2048, `signingCertificateV2`, sin `signingTime` ni sello de tiempo (PAdES-B-B), actualización incremental (el original es prefijo exacto), cadena con CA Class 2 incrustada y raíz por TSL, OCSP y CRL de RENIEC. ReFirma pidió el PIN una vez, pero con un solo archivo. Spec: RN-26.25..RN-26.28. Falta probar un lote de varios PDFs.
- **T-266 cerrada (lote, 2026-12-13):** 3 PDFs firmados en lote con ReFirma pidieron el PIN y la declaración "ACEPTO" una sola vez; salen 3 `[R].pdf` con prefijo original exacto y un `reporteFirma` sin firma. El canal asistido es viable para promociones grandes (RN-26.15). Siguiente: T-267 (dominio, pruebas en rojo).

## Iteración 48 (cont.): dominio de firma (T-267)

- **Pedido del usuario:** empezar T-267.
- **Spec:** RF-26 (RN-26.6, 26.8, 26.16..26.19, 26.25, 26.26, 26.28), INV-15, INV-16, RNF-46.
- **Tests (rojo → verde):** `test_signature_domain.py` (65). En rojo por `ModuleNotFoundError: apps.domain.signing`; en verde tras `apps/domain/signing/rules.py`.
- **Implementación:** reglas puras, sin Django: tope 1..4, estados, orden y firmante repetido, autorización y designación, validez del certificado (vigencia, no repudio, CA de confianza, revocación), perfil aceptado, `resolve_signed_at` y `public_signature_fields` (sin DNI ni datos del equipo).
- **Decisión:** los puertos se definen con la tarea que los usa (T-268, T-270) para no dejar interfaces sin test.
- **Verificación (Docker):** `pytest tests/unit` 233 pasan y 8 omitidas, `ruff check .` limpio, `lint-imports` 4/4 kept.
- **Wiki:** concepto `firma-digital-dnie`, RF-26, RNF-46, INV-15, INV-16 y ADR-027 en `fuentes/*` e índice; `test_llm_wiki.py` actualizado a 72 requisitos, 16 invariantes y 27 ADR (los conteos fijos reflejan la spec nueva).
- **Pendiente:** `make` no existe en el host; se corrió la expansión exacta del Makefile con `docker compose -f docker-compose.dev.yml run --rm backend ...`. No se ejecutó la suite de integración ni `make verify`.

## Iteración 48 (cont.): orden de emisión firmada (T-265, spec reescrita)

- **Pedido del usuario:** no firmar ni subir cada certificado; una sola firma que habilite la generación automática. Sin credenciales de la PCM, Firma Perú web no es viable.
- **Decisión (ADR-027, aceptado):** orden de emisión firmada con el DNIe (de 1 a 4 firmas, en secuencia), con raíz de Merkle de los datos de cada participante y prueba de pertenencia en cada certificado. El sello visual queda como respaldo (`signed_order_required`).
- **Compromiso aceptado por el usuario:** el PDF individual no lleva firma PAdES propia (RN-26.30).
- **Spec:** RF-26 (RN-26.1..RN-26.30), INV-15, US-13, glosario ("Orden de emisión", "Data root"). El backlog se rehízo: T-268..T-278 nuevas, T-279 (ajuste de nombres del dominio), T-280 y T-281 bloqueadas.
- **Sin cambios de código:** T-267 se reutiliza; sus reglas se aplican ahora a la orden.
- **Sobre ReFirma:** es una aplicación ClickOnce (se despliega desde la web y vive en `AppData\Local\Apps\2.0`); no hace falta tocarla.

## Iteración 48 (cont.): Merkle y nombres de la orden (T-279, T-268)

- **Pedido del usuario:** seguir con T-279 y T-268.
- **Spec:** RF-26 (RN-26.4 precisada), INV-15 (`order_already_authorized`).
- **Tests (rojo → verde):** `test_merkle_tree.py` (52, nuevos) y `test_signature_domain.py` (el caso renombrado). En rojo por `ModuleNotFoundError: apps.domain.signing.merkle` y por el código antiguo.
- **Implementación:** `apps/domain/signing/merkle.py` (JSON canónico, hoja con sal, nodo, raíz, pruebas de todas las hojas en O(n log n), verificación RFC 9162) y renombrado del error y sus mensajes en `rules.py`.
- **Prueba corregida:** una aserción exigía que un tamaño distinto (`size + 1`) fallara. Es incorrecto según RFC 9162: la raíz no compromete el tamaño y, en un árbol cercano, el camino puede ser idéntico. Se cambió por `size * 4` (otra altura) y se documentó que el tamaño lo fija la orden firmada.
- **Verificación (Docker):** `pytest tests/unit` 285 pasan y 8 omitidas, `ruff check .` limpio, `lint-imports` 4/4. Trazabilidad OK. No se corrió la suite de integración.

## Iteración 48 (cont.): persistencia de la orden firmada (T-269)

- **Pedido del usuario:** seguir con T-269.
- **Spec:** RF-26 (RN-26.1, 26.8, 26.16..26.19), INV-15, INV-16.
- **Tests (rojo → verde):** `test_signing_persistence.py` (45, integración con base real). En rojo por `ImportError: IssuanceOrder`. Dos fallos de mis pruebas al pasar a verde: `123456789` lo rechaza `varchar(8)` con `DataError` (se acepta `DatabaseError`) y el ayudante creaba una persona nueva en cada llamada.
- **Implementación:** modelos `Signer`, `IssuanceOrder`, `OrderSlot`, `OrderSignature`; campos `order`, `order_leaf_index`, `order_proof` en `Certificate` (todos o ninguno) y `signed_order_required` en `InstitutionSettings`; migraciones `0020_signing_orders` y `0021_signing_immutability` (triggers `issuance_order_immutable` y `order_signature_immutable`); puertos `SignerRepository` e `IssuanceOrderRepository`; repositorios Django registrados (`signer`, `issuance_order`); métodos `signed_order_required` y `set_signed_order_required`.
- **Decisiones:** el estado de la orden es derivado (sin columna); el `Signer` se desactiva en vez de borrarse; los repositorios traducen las violaciones de UNIQUE a errores de dominio (`signer_already_registered`, `order_code_already_exists`, `signature_slot_out_of_order`, `signer_already_signed`); `order_salt` se guarda en claro (hex) porque el DNI ya está en la base: no añade secreto que proteger.
- **Incidente:** un `python -` suelto en un comando de shell quedó esperando entrada y lo detuve; no se ejecutó Python en el host (la regla del proyecto lo prohíbe).
- **Wiki:** cuatro entidades nuevas; `test_llm_wiki.py` ahora espera 26 modelos.
- **Verificación (Docker):** `pytest` completo 737 pasan y 8 omitidas antes de añadir las páginas de wiki; `ruff check .` limpio; `lint-imports` 4/4; `makemigrations --check` sin cambios pendientes.

## Iteración 48 (cont.): PDF de la orden de emisión (T-270)

- **Pedido del usuario:** seguir con T-270.
- **Spec:** RF-26 (RN-26.3, RN-26.16..RN-26.17), RNF-03, RNF-31.
- **Tests (rojo → verde):** `test_issuance_order_pdf.py` (34). En rojo por `ModuleNotFoundError: apps.domain.signing.order_pdf`; verde a la primera, sin ajustes a las pruebas.
- **Implementación:** `apps/domain/signing/order_pdf.py`: `OrderPdfContent`, `OrderPdfSlot`, `slot_boxes` y `render_issuance_order_pdf`. Una hoja A4 con `rl_config.invariant`, metadatos fijos y la entidad como autor; texto acotado (cp1252, recorte con puntos suspensivos); sin `/JS`, `/OpenAction`, `/AA` ni `/Launch`; termina en `%%EOF`. Refactor: se limpió una expresión sobrante en el título de cada recuadro.
- **Revisión visual:** se renderizaron ejemplos de 4 y de 1 firma y se revisó el diseño a ojo (sin regresión de contenido ni solapes). No hay rasterizador en el contenedor; se usó el lector de PDF de la herramienta.
- **Decisión:** los caracteres fuera de Windows-1252 se reemplazan por `?` en vez de fallar; los nombres en español caben todos.
- **Límite:** la prueba de determinismo compara dos renders en el mismo proceso; no se probó entre procesos ni versiones de ReportLab.

## Iteración 48 (cont.): verificador de la firma PAdES (T-271)

- **Pedido del usuario:** seguir con T-271.
- **Spec:** RF-26 (RN-26.5, RN-26.7, RN-26.8, RN-26.25), INV-15, INV-16.
- **Dependencia nueva (decisión):** `pyhanko>=0.25` (MIT; instalada 0.38.2, con `pyhanko-certvalidator`, `asn1crypto`, `lxml`; `pip check` limpio). Se eligió sobre implementar CMS a mano: el análisis de ByteRange y de actualizaciones incrementales es fácil de hacer mal. Sin lockfile en el backend: la versión queda acotada solo por `>=`.
- **Tests (rojo → verde):** `test_pades_verifier.py` (21) y 12 casos nuevos de `signer_dni_from_subject` en `test_signature_domain.py`; fixtures sintéticos (`_signing_fixtures.py`: CA y firmantes ficticios, sin datos reales). Rojo por módulo inexistente; en verde dos ajustes a MIS pruebas: la CA de prueba es raíz y no se incrusta (como ReFirma), y pyHanko añade `signingCertificateV2` también en el subfiltro `adbe`, por lo que esa ausencia queda cubierta solo en la prueba de dominio.
- **Implementación:** `apps/domain/signing/verification.py` (`SignatureReport`, puerto `OrderSignatureVerifier`), `signer_dni_from_subject` en `rules.py`, `apps/infrastructure/signing/pades_verifier.py`. Comprueba: PDF previo es prefijo exacto del firmado, cantidad de firmas = previas + 1, integridad de TODAS las firmas, cobertura total del archivo en la última y perfil aceptado. No decide confianza ni revocación (T-272).
- **Refactor:** el verificador pasa un `ValidationContext` vacío y sin red, para que pyHanko no use la lista de confianza del sistema operativo.
- **Verificación:** suite completa 803 passed, 8 skipped; ruff limpio; lint-imports 4/4; trazabilidad OK.
- **Límites:** `timestamp_time` siempre es None (no se lee sellos de tiempo aún); no se probó con una firma real de ReFirma (contiene datos personales); la falla de lectura del CMS usa un `except Exception` con log, documentado en el código.

## Iteración 48 (cont.): validador del certificado del firmante (T-272)

- **Pedido del usuario:** seguir con T-272 y confirmar que los cambios estén en Docker.
- **Docker:** el código ya llegaba por el volumen, pero `cert_backend` y `cert_worker` corrían con imágenes anteriores sin pyHanko (solo `docker compose run` usaba la nueva). Se reconstruyó `worker` y se recrearon ambos; `import pyhanko` funciona en los dos y la API responde.
- **Spec:** RF-26 (RN-26.6, RN-26.27), INV-16.
- **Tests (rojo → verde):** `test_certificate_trust.py` (13). Rojo por módulo inexistente. Primer verde falló en 3 por supuestos míos de fixtures: los certificados de prueba no traían punto de distribución de CRL (sin él pyHanko no tiene qué consultar; los reales de RENIEC sí lo traen) y mi CRL "vencida" tenía fechas incoherentes.
- **Implementación:** `apps/infrastructure/signing/certificate_trust.py` (`PyHankoCertificateTrust`, `load_trust_roots`) y puerto `CertificateTrustChecker` en `verification.py`. Resultado: cadena a una raíz configurada → `issuer_trusted`; CRL/OCSP entregadas o descargadas (`allow_fetching`) → `revoked` True/False/None. Sin raíces → `trust_list_unavailable`. Se evalúa primero en `soft-fail` (detecta revocados y cadenas rotas) y luego en `hard-fail` (distingue "no revocado" de "no comprobable").
- **Verificación:** suite completa 816 passed, 8 skipped; ruff limpio; lint-imports 4/4; trazabilidad OK.
- **NO cubierto (nueva T-282):** la TSL XML oficial de INDECOPI y su verificación de firma/vigencia; caché y reintento; persistir resultado y hora de consulta. Las raíces se cargan de un directorio configurable, aún sin variable de entorno cableada.
- **NO probado:** OCSP real de RENIEC ni descarga de CRL por red (las pruebas son sin red, con CRL sintéticas); tampoco un certificado real de DNIe.

## Iteración 48 (cont.): corrección de errores 500 reportados en el navegador

- **Pedido del usuario:** no hacer commits aún; revisar tres errores vistos en la consola (logo 500, `assets/{id}/content` 500, PDF de plantilla 400).
- **Causa 1 (mía):** las migraciones 0020 y 0021 (T-269) no estaban aplicadas a la base de desarrollo (las pruebas usan una base temporal), y `GET /public/institution-settings` fallaba con «column signed_order_required does not exist». Se aplicó `migrate`; lección: tras agregar migraciones, aplicarlas también en el entorno de desarrollo.
- **Causa 2 (defecto previo):** el asset de logo `01a271ac…` existe en la base pero su archivo no está en `media/assets/logo`. Origen no determinado. El código no toleraba la ausencia: ahora el logo público cae al logo por defecto (con aviso en el log) y `assets/{id}/content` responde 404 `application/problem+json` en vez de 500. Pruebas rojas primero en `tests/api/test_theme_logo.py`.
- **Causa 3 (datos, no código):** la versión de plantilla `01a2567d…` (8/12) tiene `pdf_uri = s3://x.pdf` y un asset QR `placeholder`: datos basura de una prueba o benchmark sembrados en la base de desarrollo. El 400 es la respuesta esperada ante esa URI. No se borró nada.
- **Riesgo detectado, sin resolver:** el fixture `storage_tmp` es opcional; pruebas que no lo usan escriben en el `media/` real (hay archivos de hoy en `media/certificates`). No se probó que alguna borre archivos, por lo que no se puede afirmar la causa del archivo de logo faltante.
- **Verificación:** suite completa 818 passed, 8 skipped; ruff limpio; sin migraciones pendientes; endpoints en vivo (backend y proxy del frontend) responden 200.

## Iteración 48 (cont.): plantilla de prueba «E2E Async» en la base de desarrollo

- **Pedido del usuario:** usar Playwright «como ojos» y decidir qué hacer con el 400 de `template-versions/01a2567d…/pdf`.
- **Evidencia (Playwright en el contenedor `frontend`, solo lectura, sesión con el usuario `admin` documentado en el Makefile):** la plantilla real «Plantilla XV COREINSI» abre sin respuestas ≥400 y el certificado se ve completo; «E2E Async» (residuo de la suite e2e del 8/12, PDF `s3://x.pdf`, 0 certificados) falla con 400, y el editor lo muestra con un mensaje claro («No se pudo cargar el PDF», con Reintentar). No hay defecto de código.
- **Decisión:** se intentó borrarla con copia previa y transacción; la base lo rechazó (trigger `immutable_after_publish`, protege los placements de versiones publicadas) y la transacción se revirtió sin cambios. **No se desactivó el trigger.** En su lugar se marcó la plantilla como inactiva por la API (`PATCH /templates/{id}`), reversible.
- **Hallazgo:** `make fe-e2e` ejecuta `e2e-db-reset` (`manage.py flush`) contra la MISMA base de desarrollo; por eso había datos de e2e mezclados. No se ejecutó.

## Iteración 48 (cont.): botón «Probar conexión» de la configuración SMTP

- **Reporte del usuario:** en `/admin/settings/email` el botón «Probar conexión» no funciona.
- **Causas (tres, encadenadas):** (1) backend: `POST /email-settings/test` no capturaba errores SMTP y respondía 500 (`SMTPServerDisconnected`); tampoco validaba el destinatario (un `to` inválido devolvía 200). (2) frontend: `handleTest` descartaba el error en silencio, por lo que el botón «no hacía nada». (3) entorno: el contenedor `cert_frontend` seguía montado sobre la carpeta `cert_CEIS` (copia anterior del proyecto), no sobre `cert_CEIS_firma_electronica`; por eso los cambios de UI no se veían aunque se reiniciara (`restart` no recrea los montajes).
- **Tests (rojo → verde):** backend `test_email_settings.py` (+6: 502 `email_connection_failed`, 502 `email_authentication_failed` con la pista de «contraseña de aplicación», host inalcanzable, destinatario obligatorio/válido); frontend `EmailSettingsForm.test.tsx` (+4: muestra el motivo, confirma el envío, se deshabilita mientras prueba, borra el error al reintentar). Rojo observado en ambos lados.
- **Implementación:** vista valida con `EmailTestRequestSerializer` y traduce `SMTPAuthenticationError`/`SMTPException`/`OSError` a `DomainError` (502, mensajes en español sin datos del servidor); `exception_handler` con los dos códigos; el formulario usa `useApiMutation` (estado «Probando…», `ErrorState`). Nuevo texto `Emails.testing`.
- **Entorno:** se recreó `cert_frontend` desde esta carpeta (`up -d --force-recreate frontend`). `cert_backend` y `cert_worker` ya se habían recreado aquí. `cert_CEIS` no tenía trabajo propio (mismo commit `e44abe6`; sus archivos modificados son iguales o más viejos) y no se tocó.
- **Verificación:** Playwright en el navegador real: tras el clic el botón muestra «Probando…» y luego el error «No se pudo conectar con el servidor SMTP…»; frontend 355 pruebas, `tsc` limpio, lint sin errores; backend 835 pasadas.
- **Diagnóstico del fallo SMTP real:** red y STARTTLS hacia `smtp.gmail.com:587` funcionan desde el contenedor; Gmail corta durante la autenticación. Es cuestión de la cuenta o la contraseña (con Google Workspace se necesita una contraseña de aplicación y que el administrador la permita), no de la conexión. No se leyó ni se probó la contraseña guardada.
- **Pendiente heredado:** una prueba roja de T-273 (`test_check_reports_the_revocation_source_that_was_available`) quedó a medias.

## Iteración 48 (cont.): servicio de la orden de emisión firmada (T-273)

- **Pedido del usuario:** seguir con T-273 y eliminar el Docker antiguo para trabajar bien.
- **Docker:** tras una copia de seguridad verificada de la base (`pg_dump`, 308 objetos), se recrearon `cert_postgres`, `cert_redis` y `cert_mailhog` desde esta carpeta; los seis contenedores salen ahora de `cert_CEIS_firma_electronica`. No se borraron volúmenes ni la carpeta `cert_CEIS`.
- **Spec:** RF-26 (RN-26.3, RN-26.11..RN-26.13, RN-26.18..RN-26.20), INV-15, INV-16.
- **Tests (rojo → verde):** `tests/integration/test_issuance_order_service.py` (34, base real, verificador PAdES real, firmas sintéticas) y `tests/unit/test_pdf_safety.py` (8). Rojo por módulo inexistente.
- **Implementación:** `apps/application/signing/service.py` (`IssuanceOrderService`: crear, importar firma, anular, estado derivado, firmantes; auditoría de éxitos y fallos) y `apps/application/pdf_safety.py` (detector de JavaScript compartido con plantillas).
- **Errores encontrados por las pruebas:** (1) fallo intermitente: el escaneo de bytes `/AA` `/JS` rechazaba PDFs legítimos; se sustituyó por el análisis del modelo de objetos. (2) El primer arreglo introdujo un bucle infinito en `_resolve` (los diccionarios de pypdf devuelven `self` en `get_object()`); una ejecución quedó colgada 25 min hasta detectarla con `faulthandler`. Corregido y con prueba.
- **Lapso de proceso:** `participants.py` se escribió junto con sus pruebas sin observar el rojo; un parche se aplicó con `python` en el host (prohibido por AGENTS.md). No se repetirá.
- **Verificación:** suite completa 878 passed, 8 skipped; 8 repeticiones de las pruebas de órdenes estables; ruff limpio; lint-imports 4/4.
- **NO cubierto (nueva T-283):** bloqueo de la promoción RN-26.9 (cambiar participantes, campos o plantilla anula la orden). Tampoco hay API ni UI de órdenes (T-275..T-278) ni emisión condicionada (T-274).

## Iteración 48 (cont.): emisión condicionada a la orden firmada (T-274)

- **Pedido del usuario:** seguir con T-274.
- **Decisión de diseño:** la raíz sola no permite aislar el fallo por fila que exige RN-26.10 (si un dato cambia, la prueba recalculada de todas las filas deja de coincidir). Se guardan las hojas comprometidas de la orden en una tabla nueva `order_leaf` (migraciones 0022 y 0023, inmutable por trigger) y cada fila se compara con su propia hoja. Spec: RN-26.30.
- **Tests (rojo → verde):** `tests/integration/test_issuance_with_order.py` (10) y un test de API en `tests/api/test_enrollments.py` (409 `signed_order_required`). Rojo observado: 9 de 10 fallaban; pasaba solo el caso sin exigencia. Cubren: sin requisito no cambia nada; sin orden, con orden en espera o anulada se rechaza sin tocar la promoción; con orden autorizada cada certificado guarda `order_id`, índice y prueba verificable contra `data_root`; una fila alterada y un participante agregado después fallan solos con `order_data_mismatch`; se comprueba antes de encolar y también en el worker; las hojas no se pueden modificar ni borrar.
- **Implementación:** `OrderLeaf` y migraciones; puertos `authorized_order_id`, `add_leaves`, `leaves`; `IssuanceOrderService.create_order` guarda las hojas; `IssuanceService` (`_order_context`, `_order_binding`) valida en `issue_batch`, `_enqueue` y `process_enrollment`; `CertificateRepository.create` acepta los tres campos de la orden; códigos HTTP `signed_order_required` (409).
- **Wiki:** entidad `order-leaf` (27 modelos).
- **Verificación:** suite completa 889 passed, 8 skipped; ruff limpio; lint-imports 4/4; sin migraciones pendientes; trazabilidad OK.
- **NO cubierto:** la API y la UI de órdenes (T-275..T-278); el bloqueo de la promoción RN-26.9 (T-283). El certificado emitido todavía no muestra la orden en la verificación pública (RN-26.21, parte de T-277/T-278).

## Iteración 48 (cont.): API de firmantes y órdenes de emisión (T-275)

- **Pedido del usuario:** seguir con T-275, luego preparar el despliegue; no se usarán credenciales de la PCM (T-280 queda descartada; T-281 sigue bloqueada por documentación de RENIEC).
- **Hallazgo:** el verificador PAdES y la validación de confianza no estaban registrados en la infraestructura, así que `IssuanceOrderService` habría fallado fuera de las pruebas. Se registran en `apps/infrastructure/apps.py`.
- **Spec/contrato:** endpoints añadidos a `docs/api/openapi.yaml` (`/signers`, `/signers/{dni}`, `/issuance-orders`, `/{id}`, `/{id}/pdf`, `/{id}/signatures`, `/{id}/void`, `/signing-settings`); tipos del frontend regenerados (`lib/types.d.ts`).
- **Tests (rojo → verde):** `tests/api/test_issuance_orders_api.py` (27: autenticación, firmantes, crear/listar/consultar, descarga, subir firma, idempotencia, firmante no registrado, archivos inválidos, PDF de otra orden, anular, ajuste y su auditoría) y `tests/unit/test_directory_trust.py` (5). Rojo observado: 26 de 27 fallaban; luego pasaron todas.
- **Implementación:** `apps/api/views/issuance_order.py`; `DirectoryCertificateTrust` (raíces y CRL leídas de directorios en cada validación, sin reiniciar); ajustes `SIGNING_TRUST_ROOTS_DIR`, `SIGNING_CRL_DIR`, `SIGNING_FETCH_REVOCATION`, `SIGNING_TOLERATE_UNKNOWN_REVOCATION`; consultas `list_orders`, `signatures`, `list_all` en repositorios; `describe`, `download`, `list_orders`, `set_signed_order_required` (audita `signed_order_required_changed`) en el servicio; 24 códigos de error con su HTTP y mensaje en español.
- **Verificación:** suite completa 921 passed, 8 omitidas; ruff limpio; lint-imports 4/4; `spectacular --validate` sin avisos; prueba de superficie del contrato en verde.
- **NO cubierto:** UI (T-276), verificación pública (T-277), guía de uso (T-278), TSL oficial (T-282), bloqueo RN-26.9 (T-283). Las raíces de confianza reales de RENIEC/INDECOPI no están incluidas: hay que colocarlas en `SIGNING_TRUST_ROOTS_DIR` antes de firmar en producción (sin ellas, `trust_list_unavailable`). `make api-diff` (oasdiff en Docker) no se ejecutó.

## Iteración 48 (cont.): preparación del despliegue en Cloudflare (T-284..T-286)

- **Pedido del usuario:** preparar el despliegue para Cloudflare Workers (el proyecto ya no correrá en local ni en Docker). Se acordó la arquitectura mixta: frontend en Workers, backend en contenedor, archivos en R2 (Django, Celery, pyHanko y ReportLab no corren en Workers).
- **Hallazgos:** (1) solo existía almacenamiento en disco (`STORAGE_BACKEND` no se usaba); (2) tres sitios de la API (`assets`, QR, logo público) creaban `LocalFilesystemStorage()` directamente en vez de usar el almacenamiento registrado: con R2 se habrían guardado en disco efímero.
- **Tests (rojo → verde):** `tests/unit/test_s3_storage.py` (19, cliente en memoria con la interfaz de boto3), `tests/unit/test_storage_factory.py` (7: filesystem por defecto, s3 con configuración incompleta falla al arrancar, backend desconocido), `tests/api/test_storage_registry.py` (3; rojo observado 3 de 3 antes de corregir las vistas).
- **Implementación:** `apps/infrastructure/storage/s3.py` (`S3Storage`: `FileNotFoundError` si no existe, `OSError` ante fallas del servicio para que el worker reintente), `factory.py` (`build_storage`), ajustes `S3_*`; la API usa `get_repository("storage")`. Frontend: `@opennextjs/cloudflare` y `wrangler` (dev), `open-next.config.ts`, `wrangler.jsonc`, scripts `cf:build|preview|deploy`, `output: "standalone"` solo fuera de Cloudflare; `.gitignore`.
- **Verificación:** backend 949 passed, 8 omitidas, ruff y lint-imports limpios; frontend tsc y eslint sin errores, vitest 355 passed (una de tres ejecuciones tuvo 1 fallo intermitente de una prueba que no identifiqué; las dos siguientes pasaron); `cf:build` compila y el Worker pesa 7,4 MB (1,5 MB comprimido) según `wrangler deploy --dry-run`.
- **NO hecho / no probado:** no se ejecutó `wrangler deploy` ni se probó el Worker contra un backend real; la IP del cliente tras la reescritura del Worker (afecta a bloqueos y límites) y el aislamiento del backend frente a accesos directos están **sin resolver** (documentado en `docs/deploy/cloudflare.md`); no hay migración de archivos ya existentes en disco ni de la base; Cloudflare Containers no se evaluó.

## Iteración 48 (cont.): IP real del cliente y aislamiento del backend (T-287)

- **Pedido del usuario:** resolver los riesgos de IP y de acceso directo al backend para dejar el proyecto listo para producción.
- **Problema:** tras la reescritura del Worker el backend veía la IP de salida de Cloudflare: `django-axes` y los límites de la verificación pública habrían contado a todos los usuarios juntos; y cualquiera con la URL del backend saltaba el borde.
- **Hallazgos adicionales:** (1) `django-axes` y `PublicIPThrottle` no usaban `client_ip` (axes leía su propia IP y DRF aplicaba su `NUM_PROXIES`); (2) el `matcher` del middleware de CSP tenía `\.` en una cadena de TypeScript, que equivale a `.` y excluía todas las rutas salvo `/`: **`/login` y el resto de páginas no recibían CSP** desde T-258. Corregido con `\\.`; verificado que `/` y `/login` llevan CSP y todos sus `<script>` llevan nonce.
- **Tests (rojo → verde):** `backend/tests/unit/test_edge_trust.py` (13) y `test_health.py` (2); `frontend/tests/unit/lib/edge-headers.test.ts` (4). Cubren: IP de `X-Client-IP` solo con el secreto correcto; secreto erróneo, ausente o IP mal formada se ignoran; axes y límites usan el mismo resolutor; 403 `edge_forbidden` sin secreto; sonda `/api/v1/health` abierta; producción rechaza un secreto de menos de 32 caracteres; el navegador no puede falsear `X-Edge-Secret`, `X-Client-IP` ni `X-Forwarded-For`.
- **Implementación:** `apps/api/edge.py` (`EdgeSecretMiddleware`, comparación en tiempo constante), `apps/api/net.py` (`client_ip` confía en el borde; `axes_client_ip`), `AXES_CLIENT_IP_CALLABLE`, `PublicIPThrottle.get_ident`, `apps/api/health.py`, ajuste `EDGE_SECRET`; frontend `lib/edge-headers.ts` y `middleware.ts` (reenvío con secreto cuando `EDGE_SECRET` y `BACKEND_URL` existen en ejecución). Sin `EDGE_SECRET` el comportamiento (nginx + `NUM_PROXIES`) no cambia.
- **Verificación manual:** servidor Next real con un backend simulado: el backend recibió `X-Edge-Secret` correcto y `X-Client-IP` de `CF-Connecting-IP`, y descartó los valores falsos del navegador.
- **NO probado:** el flujo sobre Workers reales (`cf:preview`/despliegue) ni el límite de intentos fallidos con tráfico real a través de Cloudflare.

## Iteración 48 (cont.): prueba de carga y lista de salida (T-288)

- **Pedido del usuario:** terminar y dejar todo listo para subir a Cloudflare; probar con k6 una vez desplegado.
- **Entregado:** `load/verify.js` (perfiles `smoke`, `load`, `peak` hasta 1000 usuarios virtuales; umbrales de errores y p95), objetivo `make load-test` (k6 en Docker), sección «Pruebas de carga» y «Lista de salida» en `docs/deploy/cloudflare.md`.
- **Verificación:** `smoke` contra el backend local: 62 peticiones, 0 % de fallos, p95 150 ms, comprobaciones 100 %.
- **NO hecho:** no se midieron 1000 usuarios (requiere staging); no se desplegó; la interfaz de órdenes (T-276), la verificación pública con la orden (T-277) y la guía de uso (T-278) siguen pendientes.

## Iteración 48 (cont.): interfaz de firmantes y órdenes de emisión (T-276)

- **Entregado:** recurso `lib/api/resources/signing.ts`; `SignersManager` (firmantes autorizados, alta con validación de DNI, quitar con confirmación, interruptor «Exigir orden firmada para emitir») en la página `/admin/signing` y en el menú; `OrderPanel` en el detalle de la promoción (crear orden con 1–4 firmas, estado y «n de N firmas», quién firmó cada espacio, descargar PDF, subir PDF firmado, anular con motivo obligatorio). Los errores del servidor se muestran con su mensaje de dominio.
- **Tests (rojo → verde):** `signing.test.ts` (8), `OrderPanel.test.tsx` (6), `SignersManager.test.tsx` (5); la prueba de la página de promoción aísla el panel.
- **Verificación:** tsc y eslint sin errores; vitest de lo tocado en verde (11 + 142 pruebas); wiki de rutas actualizada (24 páginas).
- **NO cubierto:** probar la subida con un PDF firmado real desde el navegador (solo pruebas con mocks); el estado vacío del panel no distingue promociones que aún no están listas (el servidor responde con su error); T-277 (verificación pública con la orden), T-278 (guía de uso), T-282, T-283. `make fe-restart` y recarga con Ctrl+F5 para ver la pantalla.

## Iteración 48 (cont.): verificación pública con la orden, bloqueo y guía (T-277, T-278, T-283)

- **Pedido del usuario:** terminar lo pendiente.
- **T-283 (RN-26.9):** `IssuanceOrderService.void_live_orders` anula las órdenes vigentes (con auditoría `issuance_order_voided` y motivo) cuando se agrega o edita un participante, se reintenta uno fallido o se carga un Excel con filas aceptadas. Las vistas lo invocan solo tras un cambio exitoso. Tests `tests/api/test_order_lock.py` (5; rojo observado: 3 de 5). **Alcance:** cambiar campos o plantilla no anula la orden; el servidor igual lo detecta al emitir (RN-26.30, `order_data_mismatch`).
- **T-277 (RN-26.21, RN-26.28):** `GET /public/verify/{token}` añade `order` (código, n de N firmas, firmantes con nombre, cargo y fecha, prueba de pertenencia recalculada por el servidor y si el PDF es publicable); nuevo `GET /public/certificates/{token}/order` (PDF firmado). Nunca se expone el DNI del firmante, la sal, la raíz ni la prueba. Como los datos `Location`/`ContactInfo` viajan dentro de la firma y no se pueden quitar sin invalidarla, `signature_has_sensitive_metadata` (pdf_safety) hace que ese PDF **no se publique** (404) si alguna firma los declara. Contrato OpenAPI, tipos y wiki actualizados; pantalla pública con el bloque de la orden. Tests: `test_public_order_verification.py` (11; rojo observado: 4 de 7 iniciales), `test_pdf_safety.py` (+6), `TokenVerification.test.tsx` (+4).
- **T-278:** `docs/guia/firma-orden-emision.md` (paso a paso con ReFirma, errores frecuentes, qué ve el público).
- **Honestidad del ciclo:** las pruebas de `signature_has_sensitive_metadata` y las 4 de la pantalla pública se ejecutaron después de escribir la implementación, así que no se observó su rojo.
- **NO cubierto:** T-282 (TSL oficial automatizada); T-281 (bloqueada) y T-280 (descartada); firmas reales con DNIe y ReFirma: todo se probó con certificados sintéticos. No se comprobó si ReFirma rellena `Location`/`ContactInfo` en la práctica: si lo hace, el PDF firmado no se ofrecerá públicamente.

## Iteración 48 (cont.): TSL oficial con caché y reintento (T-282)

- **Entregado:** `apps/infrastructure/signing/trust_list.py` (`parse_trust_list`, `fetch_with_retry`, `TrustListCache`): XML sin DOCTYPE ni entidades, firma XMLDSig envuelta RSA-SHA256 contra el certificado del emisor anclado (`SIGNING_TSL_SIGNER_CERT`), `NextUpdate` vigente y solo servicios CA (`CA/QC`, `CA/PKC`) con estado `granted`. La copia local solo se reemplaza por una lista ya verificada. `DirectoryCertificateTrust` usa la TSL cuando está configurada y reintenta la revocación desconocida (`SIGNING_REVOCATION_ATTEMPTS`). Comando `manage.py refresh_trust` (TSL y CRL de `SIGNING_CRL_URLS`).
- **Tests (rojo → verde):** `test_trust_list.py` (9), `test_trust_list_cache.py` (10), `test_refresh_trust_command.py` (3). Rojo observado por módulo inexistente. Suite completa en verde; ruff limpio; lint-imports 4/4; sin migraciones.
- **Ya cubierto antes:** guardar resultado y hora de consulta con la firma (`revocation_method`, `revocation_checked_at`, T-272/T-273).
- **NO probado:** una TSL real de INDECOPI (no hay muestra: se asumió el formato ETSI TS 119 612 con firma envuelta RSA-SHA256 y c14n exclusiva; si la real usa otra canonicalización o algoritmo se rechazará hasta ampliarlo); la URL oficial y el certificado del emisor, que debe entregar el administrador; OCSP/CRL de RENIEC por red real. La caché de revocación es de CRL en disco; el OCSP en línea solo tiene reintento, sin caché.

## Iteración 48 (cont.): firmante designado por espacio en la UI (T-276, ajuste)

- **Entregado:** en `OrderPanel`, un selector «Firmante designado N» por espacio (firmantes activos o «Cualquiera registrado»). `createIssuanceOrder(enrollmentId, designated)` recibe un DNI o `null` por espacio y envía `designated_dni` solo cuando hay uno. El servidor ya lo soportaba (`signer_not_authorized`, `signer_not_designated`); no hubo cambios de backend ni de contrato.
- **Tests (rojo → verde):** `signing.test.ts` (+1), `OrderPanel.test.tsx` (+2: reserva por espacio y creación aunque falle la lista de firmantes). Rojo observado: 5 fallaban. Vitest completo 385 pasan; tsc y eslint sin errores.
- **NO cubierto:** el flujo con el servidor real (solo pruebas con mocks); no se cambió el tope de 4 firmas. `make fe-restart` y Ctrl+F5 para verlo.

## Iteración 48 (cont.): primera prueba con DNIe y cadena de RENIEC reales (T-272, T-282)

- **Hallazgos con un PDF firmado con DNIe real y ReFirma PDF 1.6:** cadena `ECEP-RENIEC CA Class 2` → `ECEP-RENIEC` → `ECERNEP PERU CA ROOT 3`; el PDF solo incrusta la `CA Class 2`; el certificado del firmante declara OCSP (`ocsp.reniec.gob.pe`) y **no** declara CRL. ReFirma escribe en `/Location` el nombre del equipo, usuario, IP local y MAC, y en `/ContactInfo` `ReFirma PDF1.6` en hexadecimal: confirma el riesgo de RN-26.28 (el PDF firmado no se publica).
- **Correcciones (rojo → verde):** (1) tolerancia de reloj de 5 min en la validación (`time_tolerance`): RENIEC fecha su respuesta OCSP por delante del reloj local y se descartaba por «too recent» (rojo observado al quitar la tolerancia); (2) `revocation_method` ahora refleja la fuente realmente usada (antes quedaba `none` aunque se consultó OCSP). Fixture: `make_identity(ocsp_url=...)`; prueba `test_an_ocsp_response_slightly_ahead_of_our_clock_is_still_accepted`.
- **Confianza instalada solo en desarrollo:** `backend/trust/roots/` con `ECEP-RENIEC` y `CA Class 2` como anclas (la `Root 3` no se instaló: no se pudo confirmar su huella en una segunda fuente; la autenticidad de la intermedia se comprobó porque verifica la `CA Class 2` incrustada en el PDF firmado). `SIGNING_FETCH_REVOCATION=true` en `.env` local.
- **Verificado a mano, no automatizado:** la validación de la cadena y el OCSP real contra RENIEC con el PDF del usuario (`confiable True, revocado False, ocsp`). La consulta por red no tiene prueba automática (la suite no usa red).
- **NO cubierto:** verificar la huella de la raíz con la fuente oficial (INDECOPI/ECERNEP) antes de producción; ruta CRL como respaldo (el mensaje «chain of trust for the CRL issuers» apareció en el diagnóstico, sin efecto con OCSP); la subida real del PDF desde el navegador se prueba a mano por el usuario.

## Iteración 48 (cont.): corrección del bloqueo por plantilla (T-283, RN-26.9)

- **Defecto encontrado:** al preparar una prueba manual se vio que la hoja firmada cubre solo DNI, nombre, correo y datos de fila del participante. T-283 se marcó «hecha» anulando la orden únicamente al cambiar participantes; **cambiar la plantilla no anulaba la orden ni se comprobaba al emitir**, contra lo que pide RN-26.9. Además, el registro anterior de esta iteración afirmaba que `order_data_mismatch` cubría ese caso: era inexacto para la plantilla.
- **Corrección (rojo → verde):** (1) al publicar o activar una versión de plantilla se anulan las órdenes vigentes de las promociones de ese tipo de certificado que no terminaron de emitir (`IssuanceOrderService.void_live_orders_for_certificate_type`, puerto `live_order_ids_for_certificate_type`, vista `template-versions/{id}/publish|activate`, auditoría `issuance_order_voided`); (2) al emitir (`issue_batch`, `_enqueue`, `process_enrollment`) la plantilla vigente debe coincidir en id y `pdf_sha256` con la de la orden, o el lote se rechaza sin tocar nada con `order_template_mismatch` (409).
- **Tests:** `test_issuance_with_order.py` (+1), `test_order_lock.py` (+3: publicar, activar, y que no se toquen otros tipos ni promociones ya emitidas). Rojo observado: la prueba de emisión no lanzaba error y las de API dejaban la orden en `awaiting_signatures`. Suite completa en verde; ruff limpio; lint-imports 4/4; sin migraciones; `spectacular --validate` sin errores; trazabilidad OK.
- **NO cubierto:** la parte «campos» de RN-26.9 (qué cambio de campos afecta a lo firmado no está definido); el cambio no se probó en el navegador; no se anulan órdenes de promociones con plantillas sin versión publicada.

## Iteración 49: PlanetScale desde Cloudflare (T-289)

- **Pedido del usuario:** usar solo Cloudflare; base de datos PlanetScale Postgres contratada desde su panel.
- **Decisión:** quedan fuera Neon y Upstash. D1 se descartó (sin transacciones desde Django) y Hyperdrive no aplica a un contenedor.
- **Tests (rojo → verde):** `tests/unit/test_managed_services.py` (6) y `tests/integration/test_database_cache.py` (2); rojo observado por módulo inexistente.
- **Implementación:** `config/settings/managed.py`; `POSTGRES_SSLMODE`, `POSTGRES_SSLROOTCERT`, `DB_POOLED`, `CACHE_BACKEND`. Sin ellas nada cambia.
- **Verificación:** suite completa 1021 pasan, 8 omitidas; ruff limpio; lint-imports 4/4; `manage.py check` con las variables nuevas.
- **NO probado:** conexión real a PlanetScale; PostgreSQL 17/18; Cloudflare Containers. Celery y su Redis siguen (T-290).

## Iteración 49 (cont.): emisión con Cloudflare Queues (T-290)

- **Pedido del usuario:** quitar la dependencia de Redis; solo Cloudflare.
- **Diseño (ADR-028, RN-09.18..RN-09.21):** adaptador `CloudflareIssuanceQueue` elegido por `ISSUANCE_QUEUE`; endpoint interno con `QUEUE_SECRET`; lotes por trozos; consumidor `frontend/workers/issuance-consumer.ts`. Celery sigue por defecto.
- **Tests (rojo → verde):** `test_cloudflare_queue.py`, `test_issuance_jobs.py`, `issuance-consumer.test.ts`. La prueba de publicar fuera del bloqueo se añadió antes de implementar.
- **Ajustes a pruebas existentes:** el endpoint interno se excluye de la superficie del contrato; el conteo de ADR pasa a 28.
- **NO probado:** Queues real, despliegue del consumidor, duración de un trozo con R2.

## Iteración 50: inicio de la migración a Cloudflare D1 (T-291)

- **Pedido del usuario:** el docente exige el stack de Cloudflare; migrar a D1, en una copia del proyecto.
- **Medición previa:** suite sobre SQLite omitiendo el SQL de PostgreSQL: 1025 pasan, 18 fallan, 1 error.
- **Tests (rojo → verde):** `test_sqlite_invariants.py` (8). `test_db_enforcement.py` y `test_email_log.py` pasan el UUID en el formato del motor.
- **Implementación:** `PostgresSQL`/`SqliteSQL`, migración `0024_sqlite_invariants`, `config/settings/test_sqlite.py`.
- **Verificación:** SQLite 1049 pasan, 2 fallan, 3 errores (`SELECT ... FOR UPDATE` y `flush` contra triggers); PostgreSQL 1043 pasan, 16 omitidas; ruff limpio; lint-imports 4/4.
- **NO probado:** nada contra D1. SQLite local tiene transacciones y `REGEXP`; D1 no ofrece transacciones interactivas.

## Iteración 51: sonda en D1 local (T-292)

- **Pedido del usuario:** continuar con la sonda de D1 local.
- **Implementación:** `deploy/cloudflare-spike/d1-probe` (volcado del esquema de Django, Worker pasarela, comprobaciones) y `make d1-probe`.
- **Resultado:** 1 comprobación falla (`no such function: REGEXP`); el resto pasa: 21 triggers, límite de 100 parámetros, `batch()` atómico, `BEGIN` rechazado. Ruff limpio en la sonda.
- **NO probado:** D1 real, *outbound handler* de Containers, latencia. `make` no está en el host: se ejecutaron los comandos `docker compose` equivalentes.

## Iteración 52: restricciones de formato sin REGEXP (T-295)

- **Pedido del usuario:** reemplazar las restricciones `REGEXP` y volver a crear los triggers.
- **Tests (rojo → verde):** `test_format_constraints.py`; en rojo, el esquema SQLite usaba `REGEXP`. Tras la migración sin triggers, `test_sqlite_invariants.py` falló en `issuance_order` y `order_leaf`.
- **Implementación:** `CharsetLength` (PostgreSQL `~`, SQLite `LENGTH` + `NOT GLOB`), migración `0025_portable_format_checks` con triggers recreados al aplicar y al revertir.
- **Verificación:** SQLite 1071 pasan, 8 omitidas, 2 fallan y 3 errores (los conocidos de T-294); PostgreSQL 1063 pasan, 18 omitidas; reversión a 0024 conserva 21 triggers; ruff y lint-imports limpios; `make d1-probe` sin fallos.
- **NO probado:** D1 real.

## Iteración 53: búsqueda por DNI y tildes en los PDF (T-296, T-297)

- **Pedido del usuario:** buscar participantes por DNI en el detalle de la promoción y corregir nombres con tildes que no se veían.
- **Causa del bug:** una tilde en forma NFD (letra + carácter combinante) salía como cuadro negro en el certificado y como `?` en la orden de firma.
- **Tests (rojo → verde):** `test_accented_names.py`, `test_participants.py` (filtro `dni`), `participant-search.test.tsx`.
- **Implementación:** `apps/domain/text.py` (`nfc`), filtro `dni` en el listado y buscador en el detalle; contrato y tipos actualizados.
- **Verificación:** backend 1072 pasan, 18 omitidas (PostgreSQL); frontend 391 pasan; type-check, ruff y lint-imports limpios; ESLint sin errores (7 advertencias).
- **NO probado:** recorrido visual en el navegador; suite sobre SQLite.

## Iteración 54: firma rota en certificados (T-298)

- **Pedido del usuario:** Acrobat mostraba «SigDict /Contents illegal data» al abrir el certificado.
- **Causa:** la plantilla estaba firmada con DNIe; al reescribir el PDF la firma se copiaba rota.
- **Test (rojo → verde):** `test_signed_template_overlay.py`.
- **Implementación:** `OverlayComposer` quita los campos de firma (RN-09.22); certificados locales regenerados con `rerender_certificates`.
- **Verificación:** backend 1073 pasan, 18 omitidas; ruff y lint-imports limpios; los 2 certificados sin `/ByteRange`.
- **NO probado:** apertura en Adobe Acrobat (la comprueba el usuario).

## Iteración 55: la limitación de la firma se muestra en el sistema (T-299)

- **Pedido del usuario:** no firmar cada certificado por ahora; que la limitación se vea en el sistema.
- **Tests (rojo → verde):** `OrderPanel.test.tsx`, `upload-pdf-field.test.tsx`.
- **Implementación:** avisos en `order-panel.tsx` y `upload-pdf-field.tsx` (RN-26.31).
- **NO probado:** recorrido visual en el navegador.

## Iteración 56: motor de Django para D1 (T-293)

- **Pedido del usuario:** aprobar el diseño de atomicidad y continuar con T-293.
- **Tests (rojo → verde):** `test_d1_backend.py`, `test_d1_http_transport.py`, `test_d1_flows.py`.
- **Implementación:** `apps/persistence/d1/` (motor, transportes), `persistence/locks.py`, migración `0026`,
  pasarela `deploy/cloudflare/d1-gateway/`, `D1_GATEWAY_URL`, emisión siempre por cola en D1 (RN-09.23).
- **Casos de uso ajustados:** la carga de Excel lee personas y participantes antes de escribir; firmantes y
  firmas comprueban la unicidad con bloqueo antes de insertar.
- **Verificación:** 13 recorridos sobre D1 local sin fallos; suite con el motor de D1: 1096 pasan, 18
  omitidas; PostgreSQL: 1096 pasan, 18 omitidas; ruff, lint-imports y `makemigrations --check` limpios.
- **Sigue fallando:** sobre SQLite puro, 2 fallos y 3 errores ya conocidos (T-294).
- **NO probado:** D1 real, Containers, latencia, lotes grandes.
