---
title: "PersonEnrollment (Inscripción de persona)"
type: entidad
tags: [entidad, modelo, inscripcion, participante, estado]
source: ["backend/apps/persistence/models/person_enrollment.py", "docs/spec/00-glossary.md", "docs/adr/ADR-014-person-enrollment-nullable-person.md", "docs/adr/ADR-015-partial-unique-person-enrollment.md"]
---

# `PersonEnrollment` (Inscripción de persona)

Relación entre una `Person` y una `Enrollment`, con los datos crudos del Excel y el
estado del proceso de emisión. Es **la unidad de trabajo** de la emisión.

**NO es** un certificado. La relación con `Certificate` es 1:1 opcional, pero son cosas distintas.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `enrollment` | FK a `Enrollment` | Promoción. |
| `person` | FK a `Person`, **nullable** | Nulo si la fila no se pudo resolver (ADR-014). |
| `batch` | FK a `EnrollmentBatch`, nullable | Lote de origen. |
| `source_row` | entero positivo | Número de fila del Excel. |
| `row_data` | JSON | Columnas crudas de la fila. Fuente de los campos `enrollment`. |
| `status` | enum `PersonEnrollmentStatus` | `pending`, `issued`, `error`, `skipped`. |
| `error_message` | texto | Motivo del último error. |

Orden: `enrollment_id`, `source_row`.

## Restricción de unicidad (INV-04, ADR-015)

`UNIQUE (enrollment, person) WHERE status <> 'skipped'`, con nombre
`uniq_enrollment_person_not_skipped`. Una persona aparece una sola vez por promoción,
salvo filas `skipped` (duplicados dentro del mismo Excel, que conservan la trazabilidad).

## Estados

```
pending ──emisión OK──▶ issued
pending ──error──────▶ error ──retry (RF-16)──▶ pending
pending ──duplicado──▶ skipped
```

Ver [[sintesis/maquinas-de-estado]].

## Relacionado
- [[entidades/enrollment]] · [[entidades/person]] · [[entidades/certificate]]
- [[conceptos/emision-por-lote]] · [[conceptos/carga-de-participantes-excel]]
- [[fuentes/invariantes]] (INV-04, INV-06)
