---
title: "Coordenadas relativas de los placements"
type: concepto
tags: [placement, coordenadas, editor, ratios]
source: ["docs/adr/ADR-002-relative-coordinates.md", "docs/spec/01-invariants.md", "backend/apps/persistence/models/field_placement.py", "backend/apps/persistence/models/image_placement.py", "frontend/lib/editor/coordinates.ts"]
---

# Coordenadas relativas de los placements

Un placement (`FieldPlacement` o `ImagePlacement`) indica dónde va un campo o una
imagen sobre la página. Las posiciones se guardan como **ratios entre 0 y 1** del
tamaño de la página, no en puntos absolutos (ADR-002). Así una plantilla funciona
igual a cualquier resolución del editor y del PDF.

## Campos de cada placement

| Campo | Significado |
|---|---|
| `page` | Página, 1-based (`page >= 1`). |
| `x_ratio`, `y_ratio` | Esquina superior izquierda, en `[0, 1]`. |
| `w_ratio`, `h_ratio` | Ancho y alto, en `(0, 1]`. |
| `z_index` | Orden de dibujo. |
| `rotation` | Rotación en grados (0, 90, 180 o 270 en el editor). |

## Restricciones (INV-03)

Están en la base como `CHECK` (`FieldPlacement` e `ImagePlacement`):

- `0 ≤ x_ratio ≤ 1`, `0 ≤ y_ratio ≤ 1`, `0 < w_ratio ≤ 1`, `0 < h_ratio ≤ 1`.
- `x_ratio ≤ 1 − w_ratio` y `y_ratio ≤ 1 − h_ratio`: la caja nunca sale de la página.
- `page ≥ 1`.

Además, `PlacementValidator` (`domain/validation/`) valida los límites y la coherencia
con el tipo de campo (INV-09).

## Dónde se convierte
En el editor, `frontend/lib/editor/coordinates.ts` convierte entre píxeles de pantalla
y ratios. El motor de render convierte los ratios a puntos del PDF al dibujar
([[conceptos/renderizado-determinista]]).

## Relacionado
- [[entidades/field-placement]] · [[entidades/image-placement]] · [[conceptos/versionado-de-plantillas]]
- [[fuentes/invariantes]]
