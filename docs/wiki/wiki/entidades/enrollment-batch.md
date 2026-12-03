---
title: "EnrollmentBatch (Lote de carga)"
type: entidad
tags: [entidad, modelo, lote, excel, idempotencia]
source: ["backend/apps/persistence/models/enrollment_batch.py", "docs/spec/00-glossary.md"]
---

# `EnrollmentBatch` (Lote de carga)

Una carga concreta de Excel dentro de una promoción. Guarda el hash del archivo para
que la misma carga no se procese dos veces, y los contadores de resultado.

**NO es** la promoción (`Enrollment`) ni una fila del Excel (`PersonEnrollment`).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `file_uri` | texto ≤ 500 | Ruta del Excel guardado. |
| `file_sha256` | texto de 64, indexado | Idempotencia por contenido. |
| `total_rows` | entero ≥ 0 | Filas leídas. |
| `ok_rows` | entero ≥ 0 | Filas válidas. |
| `error_rows` | entero ≥ 0 | Filas con error. El detalle sale en `errors.csv`. |
| `created_at` | fecha | Orden: más reciente primero. |

## Relación con la promoción

Una `Enrollment` puede tener varios lotes (varias cargas). Cada `PersonEnrollment`
apunta a su lote de origen en `batch`.

## Relacionado
- [[conceptos/carga-de-participantes-excel]] · [[entidades/enrollment]] · [[entidades/person-enrollment]]
- [[sintesis/configuracion-y-operacion]] (rendimiento, índice por hash)
