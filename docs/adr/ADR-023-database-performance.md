# ADR-023 — Base de datos y velocidad: PostgreSQL vs NoSQL

**Estado**: Aceptado
**Fecha**: 2026-10-08
**Decisores**: Arquitecto, Producto
**Requisitos afectados**: RNF-01, RNF-02, RNF-13, RNF-14, RNF-18

---

## Contexto

El cliente pide **velocidad**. Se planteó si conviene migrar a **NoSQL**
("nuestra información no está estructurada"). Este ADR evalúa el impacto real
en rendimiento y recomienda.

## Caracterización de la carga

- **Transaccional**: emitir (por lote) y revocar certificados, con
  **atomicidad** e idempotencia (INV-06).
- **Lecturas**: listados paginados (certificados, promociones, auditoría),
  verificación pública por DNI/token y descarga de PDFs.
- **Datos**: mayormente **estructurados** (relaciones con FKs); solo los
  **valores dinámicos** son semi-estructurados (`row_data`, `data_snapshot`,
  `metadata`) y ya se guardan como **JSONB**.
- **Volumen**: miles–cientos de miles de filas (no billones).
- **Cuello de botella real**: el **render de PDF** (CPU), no la base.

## Comparación (enfocada en latencia/throughput)

| Criterio | PostgreSQL (actual) | NoSQL documental (p. ej. Mongo) |
|---|---|---|
| Lectura/escritura de un registro | ~sub-ms; el tiempo lo domina la red | ~sub-ms; similar |
| Joins/filtros/paginación | Nativo y optimizable | Requiere denormalizar o `$lookup`; más latencia y mantenimiento |
| Integridad (FK, UNIQUE, CHECK, triggers) | Nativo (INV-01/03/04/05/07/09) | En la aplicación → más riesgo y código |
| Transacciones ACID multi-documento | Nativo y ligero | Existen, pero más pesadas/limitadas históricamente |
| Datos semi-estructurados | **JSONB + índices GIN** | Nativo (pero no es ventaja exclusiva) |
| Escalabilidad | Millones de filas con índices; réplicas de lectura | Escala horizontal de escritura (no la necesitas hoy) |

**Conclusión de la comparación:** NoSQL **no hace más rápido** este caso de uso.
El rendimiento lo determinan los **índices, la caché, la paginación y la
arquitectura** (trabajo pesado asíncrono), no el motor. Migrar aportaría
complejidad y **perder garantías** (atomicidad, constraints, triggers).

## Decisión

**Mantener PostgreSQL.** Los datos semi-estructurados siguen en **JSONB**
(relacional + JSON en el mismo motor). Si más adelante se requiere búsqueda
full-text/facetas a gran escala, se **añade** un buscador (p. ej. OpenSearch)
como **índice secundario**, sin reemplazar el OLTP.

## Tácticas de velocidad (accionables)

1. **Índices** para consultas calientes: `person.dni`,
   `verification_token.token`, `certificate(person_enrollment_id)`,
   `certificate.template_version_id`, `audit_log(created_at)`,
   `person_enrollment(enrollment_id, status)`,
   `template_version(template_id, published_at)`, y GIN sobre JSONB si se
   consulta por claves del snapshot.
2. **Pooling/conexión persistente**: PgBouncer + `CONN_MAX_AGE`.
3. **Caché**: Redis para verificación (TTL 60s) y conteos; `Cache-Control`
   inmutable en PDFs emitidos (ya aplicado).
4. **Paginación** obligatoria (ya implementada: 10 por defecto, 5 en la
   búsqueda pública).
5. **Emisión asíncrona** (Celery) para lotes grandes: la petición responde
   rápido y el trabajo pesado no bloquea.
6. **Evitar N+1**: `select_related`/`prefetch_related` en listados.
7. **ETag** en GETs de recursos.
8. **Read replica** si las lecturas dominan.
9. **Benchmark** (k6/Locust) de los 5 escenarios clave midiendo **p95**, no
   promedios; presupuestos en `docs/spec/04-performance.md`.

## Consecuencias

### Positivas
- Se conservan invariantes y transacciones; sin migración ni riesgo.
- La velocidad se ataca donde está el cuello (render, N+1, caché), con mejor
  retorno que cambiar de motor.

### Negativas
- Si el producto crece a búsquedas complejas, habrá que **añadir** un buscador
  secundario (costo operativo), no evitarlo.

## Referencias

- `docs/spec/04-performance.md` — presupuestos y checklist.
- ADR-006 — StorageAdapter (PDFs).
- ADR-007 — concurrencia de publicación.
- `config/settings/base.py` — `REST_FRAMEWORK`, caché Redis.
