---
title: "Versionado de plantillas"
type: concepto
tags: [plantilla, version, publicacion, inmutabilidad, rollback]
source: ["docs/adr/ADR-007-immutable-template-versioning.md", "docs/adr/ADR-022-active-template-version.md", "docs/spec/01-invariants.md", "backend/apps/application/template_version/service.py", "backend/apps/infrastructure/apps.py"]
---

# Versionado de plantillas

Una plantilla de certificado es un PDF con campos posicionados. Se versiona para que
los certificados ya emitidos no cambien cuando el diseño cambia (ADR-007).

## Ciclo de vida

```
Template (agrupador)
  └── TemplateVersion v1 (draft)  ──publicar──▶ published (inmutable)
  └── TemplateVersion v2 (draft)  ──publicar──▶ published (inmutable)
```

- `published_at` nulo ⇒ **draft**: editable.
- `published_at` no nulo ⇒ **publicada**: inmutable (INV-01). Los triggers de la
  migración `0002_invariants_triggers` impiden cambiar `FieldPlacement`,
  `ImagePlacement` y `ParagraphFormat` de una versión publicada
  (`immutable_after_publish`).
- Para cambiar una plantilla publicada se crea una nueva versión (`create_version`).

## Publicado vs. vigente (ADR-022)

Son dos cosas distintas:

- **Publicada**: versión aprobada e inmutable (`published_at`).
- **Vigente**: la que se usa al emitir. Se guarda en `CertificateType.active_version`.

Publicar una versión la activa automáticamente. `POST /template-versions/{id}/activate`
hace **rollback** moviendo el puntero a otra versión ya publicada; no duplica nada.
Si `active_version` es nulo, la emisión usa la publicada de mayor número.

## Operaciones (TemplateVersionService)

| Operación | Endpoint | Efecto |
|---|---|---|
| `create_version` | `POST /templates/{id}/versions` | Crea una versión en draft. |
| `publish` | `POST /template-versions/{id}/publish` | Fija `published_at` y activa la versión. |
| `activate` | `POST /template-versions/{id}/activate` | Rollback o cambio de vigente. |
| `preview` | `POST /template-versions/{id}/preview` | PDF de prueba con datos de ejemplo (RF-18). |
| Placements | `/template-versions/{id}/placements` | Alta, edición y baja mientras es draft. |
| PDF de fondo | `/template-versions/{id}/pdf` | Sube o reemplaza el PDF base (solo draft). |

## Interfaz
Editor en `/admin/templates/[id]` y historial en `/admin/templates/[id]/versions/[versionId]`. Ver [[sintesis/mapa-frontend]].

## Relacionado
- [[entidades/template]] · [[entidades/template-version]] · [[entidades/certificate-type]]
- [[conceptos/coordenadas-relativas]] · [[sintesis/maquinas-de-estado]]
- [[fuentes/invariantes]] (INV-01, INV-09)
