---
title: "ParagraphFormat (Formato de párrafo)"
type: entidad
tags: [entidad, modelo, formato, texto, tipografia]
source: ["backend/apps/persistence/models/paragraph_format.py", "docs/spec/00-glossary.md", "docs/spec/schemas/paragraph_format.schema.json", "backend/apps/domain/rendering/font_whitelist.py"]
---

# `ParagraphFormat` (Formato de párrafo)

Cómo se presenta el texto de un `FieldPlacement`: alineación, tipografía, color y
ajustes. Es el "formato de párrafo" de un procesador de texto, aplicado a un campo
posicionado (RF-07). Relación **uno a uno** con `FieldPlacement`.

## Campos

| Campo | Valores / por defecto |
|---|---|
| `align` | `left` (defecto), `center`, `right`, `justify`. |
| `valign` | `top` (defecto), `middle`, `bottom`. |
| `font_family` | `Helvetica` (defecto). Solo las de la lista blanca. |
| `font_size_pt` | Decimal. |
| `color_hex` | `#000000` (defecto), formato `#RRGGBB`. |
| `line_height` | Decimal. |
| `overflow` | `clip` (recortar), `shrink` (reducir), `wrap` (ajustar). |
| `uppercase` | Booleano. |
| `bold`, `italic`, `underline` | Booleanos. Se resuelven con la lista blanca de fuentes (iteración T-119). |
| `prefix`, `suffix` | Texto ≤ 50 que se añade antes y después. |
| `date_format` | `dd/MM/yyyy` (defecto) para campos de fecha. |

## Restricciones

- Trigger `trg_paragraph_format_immutable`: no cambia en una versión publicada (INV-01).
- La fuente debe estar en la lista blanca (`font_whitelist.py`); si no, `font_not_allowed`.

## Relacionado
- [[entidades/field-placement]] · [[conceptos/renderizado-determinista]]
- [[fuentes/esquemas-json]] (`paragraph_format.schema.json`)
