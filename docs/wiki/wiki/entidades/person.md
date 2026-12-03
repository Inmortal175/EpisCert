---
title: "Person (Persona)"
type: entidad
tags: [entidad, modelo, persona, dni, pii]
source: ["backend/apps/persistence/models/person.py", "docs/spec/00-glossary.md", "docs/spec/01-invariants.md"]
---

# `Person` (Persona)

Identidad única de una persona física, identificada por su DNI. Solo contiene datos de
identidad.

**NO es** el participante de un curso (eso es `PersonEnrollment`), ni el titular de un
certificado (esa relación se obtiene por `PersonEnrollment` → `Certificate`).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `dni` | texto ≤ 20, **único** | Clave de negocio (INV-05). |
| `full_name` | texto ≤ 255 | Nombre completo. Dato personal. |
| `email` | correo ≤ 255, opcional | Destino de los envíos. Dato personal. |
| `created_at`, `updated_at` | fechas | |

Orden: `full_name`.

## Ciclo de vida

- Se crea (o se actualiza, por upsert) en la primera carga de Excel que la menciona ([[conceptos/carga-de-participantes-excel]]).
- **Nunca se elimina** (glosario).
- Es PII: no aparece en las respuestas públicas (RNF-06). Ver [[conceptos/anti-enumeracion-y-rate-limit]].

## Relacionado
- [[entidades/person-enrollment]] · [[conceptos/verificacion-publica]]
- [[fuentes/invariantes]] (INV-05)
