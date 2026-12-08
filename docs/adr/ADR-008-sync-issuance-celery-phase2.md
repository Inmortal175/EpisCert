# ADR-008 — Emisión sincrónica en fase 1, Celery en fase 2

**Estado**: Aceptado — fase 2 activada y precisada por ADR-026 (2026-12-08)
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: RF-09, INV-06, RNF-01, RNF-15, OBJ-03
**Controles ISO 27001**: A.8.16 (monitoreo)

---

## Contexto

La emisión por lote (US-04) procesa todos los `PersonEnrollment` en
`pending` de un `Enrollment`: construye snapshot, renderiza el PDF,
genera QR, persiste y actualiza estados. Para lotes grandes esto puede
superar el tiempo razonable de una request HTTP.

Restricciones y metas:

- Fase 1: volumen moderado; se prioriza simplicidad operativa.
- RNF-01: emitir 1.000 certificados en < 10 min.
- RNF-15: escalar horizontalmente añadiendo workers Celery.
- INV-06: la emisión es idempotente por `PersonEnrollment`; re-ejecutar
  no duplica certificados.

`AGENTS.md` fija "Worker: Celery (fase 2)". El diagrama
`docs/diagrams/deployment.puml` incluye los contenedores `worker` y
`beat` marcados como fase 2, y `docs/diagrams/component.puml` muestra el
"Worker (Celery)" que consume la cola `issuance`. `backend/pyproject.toml`
ya declara `celery` y `redis`, y `backend/config/celery.py` existe.

## Opciones consideradas

### Opción A — Emisión siempre sincrónica
- **Pro**: La más simple; sin broker ni workers.
- **Contra**: Lotes grandes bloquean la request y pueden exceder timeouts;
  no escala (contradice RNF-15).
- **Veredicto**: ❌ Rechazada como solución definitiva (válida solo para
  fase 1 y lotes pequeños).

### Opción B — Emisión siempre asíncrona (Celery desde el día 1)
- **Pro**: Escala y no bloquea requests.
- **Contra**: Añade broker, workers, `beat`, monitoreo y complejidad
  operativa antes de necesitarla; dificulta el desarrollo y el testeo en
  fase 1.
- **Veredicto**: ❌ Rechazada para fase 1.

### Opción C — Sincrónica en fase 1, Celery en fase 2 (por umbral)
- **Pro**: Simplicidad ahora; escalado después sin cambiar la lógica de
  dominio (INV-06 hace la migración segura).
- **Pro**: El mismo `IssuanceService` es invocado por la API (fase 1) o
  por una tarea Celery (fase 2).
- **Contra**: Hay que definir un umbral y gestionar la UX de "en curso".
- **Veredicto**: ✅ Aceptada.

## Decisión

**Se adopta la Opción C.**

- **Fase 1 (sincrónica)**: `POST /enrollments/{id}/issue` ejecuta
  `IssuanceService.issue_batch(enrollment)` en el proceso web y devuelve
  `BatchResult`. Adecuado para lotes pequeños/medianos (umbral inicial:
  ≤ 100 filas).
- **Fase 2 (asíncrona)**: para lotes que superan el umbral, la API encola
  una tarea Celery `issue_enrollment_batch(enrollment_id)` y responde
  `202 Accepted` con un identificador de tarea; el progreso se consulta
  por un endpoint de estado. `Celery Beat` corre además los jobs
  programados (retención 30d/90d/5a de ADR-006, alertas de RNF-26).
- **El dominio no cambia entre fases**: `IssuanceService` es agnóstico al
  transporte. La tarea Celery es un adaptador delgado que lo invoca.
- **Idempotencia (INV-06)**: la tarea puede reintentarse sin duplicar; por
  cada `PersonEnrollment` con `Certificate` existente se omite. El
  `Enrollment` se bloquea con `SELECT ... FOR UPDATE` durante la
  transición de estado.
- **Aislamiento de errores (RN-09.2)**: un fallo por fila marca
  `error` y no aborta el lote.
- **Worker**: el contenedor `worker` está definido en `docker-compose.dev.yml`
  y `docker-compose.prod.yml`. Estuvo dormido bajo el perfil `celery` hasta la
  fase 2; desde ADR-026 arranca siempre (`make up`, `make prod-up`). El
  broker/result backend usan Redis (DB 1/2).

## Consecuencias

### Positivas
- Fase 1 sin dependencia operativa de broker/workers; desarrollo y testeo
  simples y deterministas.
- Migración a fase 2 sin reescribir `domain`/`application` (gracias a
  INV-06 y a que `IssuanceService` no conoce Celery).
- Escalado horizontal añadiendo workers (RNF-15).
- Los lotes grandes no bloquean la request ni exceden timeouts.
- Un solo lugar para la lógica de emisión (sin duplicar entre web y worker).

### Negativas
- Fase 1: lotes grandes pueden bloquear la request; se mitiga con el
  umbral y, si crece el volumen, activando fase 2.
- Fase 2: suma broker, workers, `beat` y monitoreo (más superficie
  operativa).
- Hay que definir y comunicar el umbral y la UX de "emisión en curso".

### Neutras
- El contenedor `worker` y `config/celery.py` ya existen; activarlos es
  cambiar un perfil y una variable, no reescribir código.
- Redis cumple 3 roles (cache, rate limiting, broker) — `deployment.puml`.

## Implementación

- `apps/application/issuance/` con `IssuanceService.issue_batch()` (puro
  respecto al transporte).
- Fase 1: la vista DRF llama al servicio en línea; devuelve `BatchResult`.
- Fase 2: `apps/infrastructure/celery/tasks.py` con
  `@shared_task(bind=True, acks_late=True, autoretry_for=(...),
  retry_backoff=True, max_retries=N)` que invoca el mismo servicio.
  `autodiscover_tasks()` ya está configurado en `config/celery.py`.
- Estado de la tarea: endpoint de consulta
  `GET /api/v1/issuance-tasks/{task_id}` →
  `{ task_id, status, progress: {total, issued, errors, skipped},
  started_at, finished_at, result }`. El contrato OpenAPI se definirá en
  la Iteración 5.
- Persistencia del progreso: además del result backend de Redis (que tiene
  TTL), considerar una tabla durable `IssuanceTask` para auditoría e
  histórico de emisiones en el panel de admin.
- Umbral configurable por entorno (p. ej. `ISSUANCE_ASYNC_THRESHOLD=100`).
- `Celery Beat` para jobs programados (retención, alertas).
- Monitoreo (A.8.16): alertas si la cola crece o hay tareas fallidas
  reiteradas.

## Referencias

- `docs/spec/02-use-cases.md` — US-04 (emisión por lote).
- `docs/spec/03-requirements.md` — RF-09 (RN-09.1..6), RNF-01, RNF-15; OBJ-03.
- `docs/spec/01-invariants.md` — INV-06 (idempotencia).
- `docs/spec/04-performance.md` — "Celery para emisión de lotes > 100 filas" (fase 2).
- `docs/diagrams/deployment.puml` — contenedores `worker` y `beat` (fase 2).
- `docs/diagrams/component.puml` — "Worker (Celery)" consumiendo cola `issuance`.
- `docs/diagrams/seq-issuance.puml` — flujo de emisión idempotente.
- `AGENTS.md` — "Worker: Celery (fase 2)".
- `backend/config/celery.py`, `backend/pyproject.toml`, `docker-compose.dev.yml` (perfil `celery`).
- ADR-003 — snapshot congelado (idempotencia y re-render).
- ADR-006 — jobs de retención en Celery Beat.
- ADR-013 — `application` no depende de Celery; la tarea es un adaptador.
