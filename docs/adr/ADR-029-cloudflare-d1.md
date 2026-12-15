# ADR-029 — Base de datos en Cloudflare D1

**Estado**: Aceptado (diseño de atomicidad aprobado el 2026-12-14; falta validar en D1 real)
**Fecha**: 2026-12-14
**Decisores**: Producto
**Requisitos afectados**: RNF-47, RNF-14

## Contexto

El curso exige que todo use el stack de Cloudflare. PostgreSQL (incluido PlanetScale creado desde su
panel) queda fuera. D1 usa SQLite, se accede desde un Worker y no ofrece transacciones interactivas:
la unidad atómica es `batch()`.

## Decisión

- La base de datos será D1.
- Django sigue en Cloudflare Containers y accede a D1 mediante un *outbound handler* del Worker.
- Un motor de Django propio (`apps/persistence/d1`, sobre el de SQLite) mantiene `transaction.atomic()`:
  las lecturas van a D1 al momento y las escrituras del bloque viajan juntas en un `batch()` al confirmar.
  Un bloque anidado que falla descarta solo sus escrituras.
- Leer una tabla con escrituras pendientes es un error (`PendingReadError`), no un dato viejo.
- `SELECT ... FOR UPDATE` se sustituye por un bloqueo temporal en `write_lease` (`persistence/locks.py`).
  El lote empieza comprobando que el bloqueo sigue siendo propio (`tx_guard`); si no, no aplica nada.
- La emisión va siempre por la cola (RN-09.23).
- El contenedor llega a D1 por la pasarela `deploy/cloudflare/d1-gateway` (`D1_GATEWAY_URL`).

## Límites del motor

- Las tablas de librerías (usuarios, sesiones, `axes`, tokens, caché) se escriben al momento: un `rollback`
  no las deshace. Usan IDs autonuméricos, que un lote diferido no puede devolver.
- Dentro de un bloque, `update()` y `delete()` devuelven 1 sin saber cuántas filas cambian.
- El bloqueo solo detiene a quien también lo pide; una escritura directa no espera.
- En una carrera sin bloqueo (p. ej. dos revocaciones a la vez), la restricción única rechaza el lote al
  confirmar: no se corrompe nada, pero el error puede salir como 500 en vez del error de dominio.
- Si la red falla durante un `batch()`, no se sabe si se aplicó.

## Resultado de la sonda en D1 local (T-292, 2026-12-14)

`make d1-probe` carga el esquema real de Django en el D1 local de Wrangler y lo consulta por HTTP desde otro
contenedor. Falta repetirlo en una base D1 real.

| Comprobación | Resultado |
|---|---|
| Tablas, índices y 21 triggers | Se crean; los triggers rechazan lo previsto |
| `CHECK` con `REGEXP` | Falló (`no such function: REGEXP`); resuelto en T-295 |
| Las 5 restricciones de formato con `LENGTH` y `NOT GLOB` | Rechazan los valores inválidos |
| Parámetros por consulta | 100 pasan; 101 fallan |
| `batch()` | Atómico ante restricciones y triggers; una lectura ve las escrituras previas del lote |
| `UPDATE` condicional sin filas | No aborta el lote; una inserción en una tabla con `CHECK` sí sirve de guarda |
| `BEGIN` / `SAVEPOINT` | Rechazados |

Consecuencias para T-293 y T-294:

- Los formatos se declaran con `CharsetLength` (`apps/persistence/constraints.py`), no con `__regex`.
- Toda migración que cambie columnas o restricciones de una tabla con triggers debe recrearlos: SQLite
  rehace la tabla y los borra (ver `0025`; `test_sqlite_invariants.py` lo detecta).
- Las guardas de concurrencia deben abortar el lote; comprobar `changes = 0` después no basta.

## Comprobación del motor (T-293)

| Comprobación | Resultado |
|---|---|
| `make d1-flows`: 13 recorridos de casos de uso contra el D1 local de Wrangler, por la pasarela | Pasan, incluidos bloqueo perdido y triggers |
| `make test-d1-engine`: suite completa con el motor sobre SQLite | Pasa; 10 pruebas excluidas con su motivo en `tests/d1_suite.py` |

## Riesgos abiertos

- Nada se ha probado en una base D1 real ni desde un contenedor de Cloudflare (*outbound handler*).
- Cada consulta es una llamada HTTP nueva: falta medir la latencia.
- No probado con lotes grandes: una carga de Excel con cientos de filas va en un solo `batch()` y puede
  chocar con los límites de D1 (consultas por invocación, duración y tamaño de sentencia).
- No hay todavía forma de crear o migrar el esquema en una D1 real (solo el ayudante de las pruebas).

## Alternativas descartadas

- `django-cf`: desactiva las transacciones, sin más garantía.
- SQLite en Durable Objects: sus transacciones no abarcan varias llamadas desde el contenedor.
- Reescribir el backend en TypeScript: rehacer PDF, firma DNIe y unas 1000 pruebas.
- Columna de versión por tabla, o un bloqueo global de escritura (el render del PDF ocurre dentro de la
  transacción).
