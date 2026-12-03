---
title: "TemplateVersion (Versión de plantilla)"
type: entidad
tags: [entidad, modelo, version, plantilla, inmutable]
source: ["backend/apps/persistence/models/template_version.py", "docs/spec/00-glossary.md", "docs/adr/ADR-007-immutable-template-versioning.md", "docs/adr/ADR-022-active-template-version.md"]
---

# `TemplateVersion` (Versión de plantilla)

Un PDF concreto con su conjunto de `FieldPlacement` e `ImagePlacement`. Es la **unidad
inmutable de diseño**: al publicarla deja de poder cambiarse (INV-01).

**NO es** la plantilla lógica (`Template`).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `template` | FK a `Template` | |
| `version` | entero positivo | Número de versión. Único por plantilla. |
| `pdf_uri` | texto ≤ 500 | Ruta del PDF base en el almacenamiento. |
| `pdf_sha256` | texto de 64 | Hash del PDF base. |
| `page_count` | entero, por defecto 1 | Páginas del PDF. |
| `width_pt`, `height_pt` | decimales | Tamaño de página en puntos. |
| `pdf_presigned` | booleano | Si el PDF ya viene firmado: se usa `OverlayComposer`. |
| `published_at` | fecha, nulo | Nulo = draft; no nulo = publicada e inmutable. |
| `created_at` | fecha | |

Restricción: `(template, version)` único (`uq_template_version_template_number`).
Orden: `template_id`, `version`.

## Estados

```
draft (published_at = NULL)  ── editable: placements, PDF base
   │ publish
   ▼
published (published_at != NULL)  ── inmutable (triggers de la migración 0002)
```

Publicar la activa como versión **vigente** del tipo (ADR-022). Ver
[[conceptos/versionado-de-plantillas]].

## Relacionado
- [[entidades/template]] · [[entidades/field-placement]] · [[entidades/image-placement]]
- [[entidades/certificate-type]] (`active_version`) · [[conceptos/renderizado-determinista]]
- [[fuentes/invariantes]] (INV-01)
