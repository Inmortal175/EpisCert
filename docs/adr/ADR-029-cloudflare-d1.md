# ADR-029 — Base de datos en Cloudflare D1

**Estado**: Propuesto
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
- **Propuesta, por validar (T-292):** `UnitOfWork.atomic()` acumula las escrituras y las envía en un solo
  `batch()`; las carreras se evitan con restricciones únicas y actualizaciones condicionales.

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

## Riesgos abiertos

- Dentro de un bloque, una lectura no vería las escrituras acumuladas: hay que revisar cada caso de uso.
- `SELECT ... FOR UPDATE` no existe.
- Confirmado solo en D1 local, no en D1 real: triggers, restricciones de formato y `batch()`.
- Sin probar: el *outbound handler* que une el contenedor con D1.
- Máximo 100 parámetros por consulta; las inserciones masivas deben partirse.
- Cada consulta es una llamada HTTP: la latencia de la emisión por lote debe medirse.

## Alternativas descartadas

- `django-cf`: desactiva las transacciones, sin más garantía.
- SQLite en Durable Objects: sus transacciones no abarcan varias llamadas desde el contenedor.
- Reescribir el backend en TypeScript: rehacer PDF, firma DNIe y unas 1000 pruebas.
