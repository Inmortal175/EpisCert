---
title: "ImagePlacement (Colocación de imagen)"
type: entidad
tags: [entidad, modelo, placement, imagen, qr]
source: ["backend/apps/persistence/models/image_placement.py", "docs/adr/ADR-016-qr-placement-asset-kind.md", "docs/spec/00-glossary.md"]
---

# `ImagePlacement` (Colocación de imagen)

Posición y tamaño de un `Asset` (firma, sello, logo o QR) sobre una `TemplateVersion`.

**NO es** la imagen: eso es `Asset`.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `template_version` | FK | |
| `asset` | FK a `Asset` | La imagen. |
| `page`, `x_ratio`, `y_ratio`, `w_ratio`, `h_ratio`, `z_index`, `rotation` | igual que `FieldPlacement` | Mismos límites. |
| `only_if_presigned_false` | booleano, por defecto `false` | Si `true`, no se aplica cuando la plantilla es `pdf_presigned`. |

## El QR es un ImagePlacement

Por ADR-016, el QR de verificación no tiene modelo propio. Es un `ImagePlacement` cuyo
`asset.kind` es `qr`. `IssuanceService` lo localiza y ahí superpone el QR generado
([[conceptos/token-qr-opaco]]).

## Restricciones y triggers

- Mismos `CHECK` que `FieldPlacement` (INV-03).
- `trg_image_placement_immutable` impide cambiar placements de versiones publicadas.
- Orden: `template_version_id`, `z_index`, `id`.

## Relacionado
- [[entidades/asset]] · [[entidades/template-version]] · [[conceptos/renderizado-determinista]]
- [[fuentes/adr-indice]] (ADR-016)
