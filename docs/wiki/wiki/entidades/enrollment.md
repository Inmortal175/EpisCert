---
title: "Enrollment (Promoción)"
type: entidad
tags: [entidad, modelo, promocion, enrollment, estado]
source: ["backend/apps/persistence/models/enrollment.py", "backend/apps/persistence/models/enums.py", "docs/spec/00-glossary.md", "docs/spec/02-use-cases.md"]
---

# `Enrollment` (Promoción)

Agrupa a las personas que recibirán un tipo de certificado en una fecha determinada.
Por ejemplo, "Promoción 2025-1". Es la unidad sobre la que se carga Excel y se emite.

**NO es** la inscripción individual (`PersonEnrollment`) ni un lote de Excel
(`EnrollmentBatch`).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `certificate_type` | FK a `CertificateType` | Tipo que se emitirá. |
| `name` | texto ≤ 255 | Nombre de la promoción. |
| `issue_date` | fecha, nula | Fecha de emisión. Alimenta el campo de sistema `issue_date`. |
| `status` | enum `EnrollmentStatus` | Ver estados abajo. |
| `created_at`, `updated_at` | fechas | |

Orden: `-created_at`.

## Estados

```
draft ──mark-ready──▶ ready ──issue──▶ issuing ──▶ issued ──▶ archived
```

- `draft`: se puede editar y cargar participantes.
- `ready` (RF-05): marcada como lista para emitir. La emisión exige al menos una `PersonEnrollment` `pending` (guard de US-04).
- `issuing`: la emisión está en curso.
- `issued`: emisión terminada.
- `archived`: archivada.

Ver [[sintesis/maquinas-de-estado]].

## Relaciones

- Muchos `EnrollmentBatch` (cargas de Excel).
- Muchas `PersonEnrollment` (participantes).

## Operaciones

- `/admin/enrollments`, `/new`, `/[id]`, `/[id]/upload`, `/[id]/issue`.
- API: `/enrollments`, `/enrollments/{id}`, `/enrollments/{id}/mark-ready`, `/enrollments/{id}/issue`, `/enrollments/{id}/send-emails`.

## Relacionado
- [[conceptos/emision-por-lote]] · [[conceptos/carga-de-participantes-excel]]
- [[entidades/person-enrollment]] · [[entidades/enrollment-batch]] · [[entidades/certificate-type]]
- [[fuentes/casos-de-uso]] (US-04)
