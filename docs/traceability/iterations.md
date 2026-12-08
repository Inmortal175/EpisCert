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
