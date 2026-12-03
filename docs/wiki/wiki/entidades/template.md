---
title: "Template (Plantilla)"
type: entidad
tags: [entidad, modelo, plantilla, template]
source: ["backend/apps/persistence/models/template.py", "docs/spec/00-glossary.md"]
---

# `Template` (Plantilla)

Agrupador lógico de las versiones de un mismo diseño de certificado. Por ejemplo, la
plantilla "Diploma de honor" tiene la versión 1, la 2, etc.

**NO es** un PDF concreto: eso es `TemplateVersion`.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `certificate_type` | FK a `CertificateType` | Tipo al que pertenece. |
| `name` | texto ≤ 255 | Nombre de la plantilla. |
| `active` | booleano | Por defecto `true`. |
| `created_at`, `updated_at` | fechas | De `TimeStampedModel`. |

Orden: `certificate_type_id`, `name`.

## Ciclo de vida

Se crea una vez por `CertificateType` (o varias si hay diseños alternativos). Nunca se
elimina, porque sus versiones publicadas son inmutables.

## Operaciones

- `/admin/templates`, `/admin/templates/new`, `/admin/templates/[id]`.
- API: `/templates`, `/templates/{id}`, `/templates/{id}/versions` (crea una versión en draft).

## Relacionado
- [[entidades/template-version]] · [[entidades/certificate-type]]
- [[conceptos/versionado-de-plantillas]]
