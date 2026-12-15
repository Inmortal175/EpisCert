# Log de operaciones

<!-- Formato: ## [YYYY-MM-DD] operacion | Detalle -->
<!-- Parseable: grep "^## \[" log.md | tail -10 -->

## [2026-10-09] init | Wiki de la aplicación creada (RNF-45)
- Esquema en `CLAUDE.md`; índice, registro y estructura `wiki/{fuentes,conceptos,entidades,sintesis}`.
- Spec previa: RNF-45 añadido a `docs/spec/03-requirements.md`; fila en `docs/traceability/matrix.md`; tarea T-214/T-215 en `docs/spec/05-backlog.md`.
- Pruebas que fijan la cobertura: `backend/tests/unit/test_llm_wiki.py` (backend) y `frontend/tests/unit/wiki/routes.test.ts` (frontend). Primero en rojo, luego en verde.

## [2026-10-09] ingest | Fuentes de la especificación (docs/spec)
- Glosario, invariantes (INV-01..INV-12), casos de uso (US-01..US-10), RF-01..RF-23, RNF-01..RNF-45, rendimiento y backlog.
- Páginas: `fuentes/glosario-canonico`, `fuentes/invariantes`, `fuentes/casos-de-uso`, `fuentes/requisitos-funcionales`, `fuentes/requisitos-no-funcionales`, `fuentes/rendimiento`, `fuentes/backlog`.

## [2026-10-09] ingest | ADR, OpenAPI, diagramas y trazabilidad
- 24 ADR (`fuentes/adr-indice`), contrato `docs/api/openapi.yaml` (`fuentes/contrato-openapi`), 17 diagramas PlantUML (`fuentes/diagramas`), matriz (`fuentes/matriz-trazabilidad`), registro de iteraciones (`fuentes/registro-iteraciones`), README/AGENTS/IMPROVEMENTS (`fuentes/readme-agents-y-mejoras`), esquemas JSON y mapeo ISO 27001.

## [2026-10-09] ingest | Código: modelos, servicios, API y frontend
- 20 modelos ORM → `entidades/*` (campos, restricciones y estados verificados contra `backend/apps/persistence/models/`).
- Servicios de `backend/apps/application/`, adaptadores de `backend/apps/infrastructure/`, vistas de `backend/apps/api/`, rutas de `frontend/app/`.
- Síntesis: `sintesis/mapa-backend`, `sintesis/mapa-frontend`, `sintesis/referencia-api`, `sintesis/flujos-end-to-end`, `sintesis/maquinas-de-estado`, `sintesis/modelo-de-datos`, `sintesis/configuracion-y-operacion`, `sintesis/seguridad-y-privacidad`, `sintesis/estado-del-proyecto`, `sintesis/inconsistencias-detectadas`.

## [2026-10-09] query | Verificación del ciclo (rojo → verde)
- `backend/tests/unit/test_llm_wiki.py`: 9 pasaron tras escribir la wiki (antes: 9 fallaban).
- `frontend/tests/unit/wiki/routes.test.ts`: 1 pasó (antes: fallaba por wiki ausente).
- `make verify` equivalente: 80 requisitos con evidencia.
- Suite `tests/unit` del backend: 101 pasaron. `ruff check` OK.

## [2026-10-09] lint | Hallazgos de la primera pasada
- Discrepancia: ADR-010 fija el access token en 15 min; `backend/config/settings/base.py` lo configura en 30 min. Registrado en `sintesis/inconsistencias-detectadas`.
- IDs referenciados pero no declarados en la spec: RF-24, INV-13, US-11 (usados en ADR-024 y en el backlog). Registrado en la misma página.

## [2026-10-09] update | Identidad institucional y corrección de envío (iteración 35)
- Wiki actualizada: RF-25 en `fuentes/requisitos-funcionales`, ADR-025 en `fuentes/adr-indice`, entidad `entidades/institution-settings`, rutas y endpoints nuevos en `sintesis/mapa-frontend` y `sintesis/referencia-api`.
- Conteos del test de integridad actualizados: 69 requisitos (RF-24 sigue sin declarar), 25 ADR, 21 modelos.

## [2026-10-09] update | Datos de contacto y vista previa del correo (iteración 37)
- Wiki actualizada: endpoint `POST /institution-settings/preview` en `sintesis/referencia-api`, campos de contacto en `entidades/institution-settings`, vista previa en `sintesis/mapa-frontend`.

## [2026-12-08] update | Cola de emisión y caché de verificación (iteración 39, spec)
- ADR-026 añadido a `fuentes/adr-indice` (Celery en lugar de Kafka, caché de verificación invalidado por el admin, `ETag` en descargas, PDFs fuera de Redis). ADR-008 marcado como activado por ADR-026.
- Conteo del test de integridad actualizado: 26 ADR.

## [2026-12-08] update | Emisión asíncrona y caché de verificación (iteración 39, cierre)
- `conceptos/emision-por-lote`: umbral de emisión asíncrona, `202`, avance por `GET /enrollments/{id}`, reanudar y worker obligatorio (ADR-026).
- `fuentes/adr-indice`: ADR-026.

## [2026-12-08] update | Cierre de pendientes (iteraciones 40 a 45)
- INV-13 e INV-14 en `fuentes/invariantes`; auditoría inmutable en `conceptos/auditoria` y `entidades/audit-log`.
- Hallazgos resueltos retirados de `sintesis/inconsistencias-detectadas`, `sintesis/seguridad-y-privacidad`, `conceptos/cifrado-de-credenciales` y `conceptos/branding-y-tema`.

## [2026-12-08] update | Sesión de 12 h revocable (iteración 46)
- `conceptos/autenticacion-jwt` reescrita en su política; entidad nueva `entidades/revoked-session`. Conteo: 22 modelos.

## [2026-12-13] update | Firma digital con DNIe (iteración 48)
- Concepto nuevo `conceptos/firma-digital-dnie`; RF-26, RNF-46, INV-15, INV-16 y ADR-027 en `fuentes/*` y en el índice.
- Reescrito `conceptos/firma-digital-dnie` para la orden de emisión firmada (ADR-027 aceptado); RF-26, INV-15 y ADR-027 actualizados en `fuentes/*`.
- Cuatro entidades nuevas (`signer`, `issuance-order`, `order-slot`, `order-signature`); `certificate` e `institution-settings` con los campos de la orden. Conteo: 26 modelos.

## [2026-12-13] update | Hojas comprometidas de la orden (T-274)
- Entidad nueva `order-leaf` (modelo `OrderLeaf`, tabla `order_leaf`, inmutable por trigger). Conteo: 27 modelos.

## [2026-12-13] update | API de firmantes y órdenes (T-275)
- `sintesis/referencia-api`: 8 rutas nuevas (`/signers`, `/issuance-orders...`, `/signing-settings`); 57 rutas en el contrato.

## [2026-12-14] update | Cola de emisión en Cloudflare (T-290)
- `conceptos/emision-por-lote` y `fuentes/adr-indice`: ADR-028.

## [2026-12-14] update | Migración a D1 (T-291)
- `fuentes/adr-indice` y `fuentes/requisitos-no-funcionales`: ADR-029 y RNF-47.

## [2026-12-14] update | Sonda en D1 local (T-292)
- ADR-029: resultado de la sonda (D1 rechaza `REGEXP`).

## [2026-12-14] update | Formatos sin REGEXP (T-295)
- ADR-029: `CharsetLength` sustituye a `__regex`.

## [2026-12-14] update | Búsqueda por DNI y tildes (T-296, T-297)
- RN-03.8, RN-03.9 y RN-07.6.

## [2026-12-14] update | Firma rota en certificados (T-298)
- RN-09.22.

## [2026-12-14] update | Limitación de firma visible (T-299)
- RN-26.31.

## [2026-12-14] update | Motor de Django para D1 (T-293)
- ADR-029 aceptado, RN-09.23 y RNF-47.
