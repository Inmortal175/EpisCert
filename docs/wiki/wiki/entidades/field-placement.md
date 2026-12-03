---
title: "FieldPlacement (Colocación de campo)"
type: entidad
tags: [entidad, modelo, placement, campo, coordenadas]
source: ["backend/apps/persistence/models/field_placement.py", "backend/apps/persistence/models/base.py", "docs/spec/00-glossary.md", "backend/apps/persistence/migrations/0002_invariants_triggers.py"]
---

# `FieldPlacement` (Colocación de campo)

Posición y tamaño de un `FieldDefinition` sobre una `TemplateVersion`. Usa coordenadas
relativas (ADR-002, [[conceptos/coordenadas-relativas]]).

**NO es** el formato del texto: eso es `ParagraphFormat` (uno a uno).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `template_version` | FK | Versión a la que pertenece. |
| `field_definition` | FK | Campo que dibuja. |
| `page` | entero ≥ 1 | Página, 1-based. |
| `x_ratio`, `y_ratio`, `w_ratio`, `h_ratio` | decimales en [0, 1] | Caja relativa. |
| `z_index` | entero, por defecto 0 | Orden de dibujo. |
| `rotation` | decimal, por defecto 0 | Grados. |

Hereda los campos de `PlacementBoundsMixin` (definidos en `persistence/models/field_placement.py`).

## Restricciones

- `CHECK` de ratios y de límites: `x + w ≤ 1`, `y + h ≤ 1`, `page ≥ 1` (INV-03).
- Unicidad `uq_field_placement_version_field` sobre (`template_version`, `field_definition`).
- Triggers `trg_field_placement_immutable`: no se puede cambiar una versión publicada (INV-01).
- Orden: `template_version_id`, `z_index`, `id`.

## Relacionado
- [[entidades/paragraph-format]] · [[entidades/field-definition]] · [[entidades/template-version]]
- [[conceptos/renderizado-determinista]] · [[fuentes/invariantes]]
