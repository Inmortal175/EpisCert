---
title: "Renderizado determinista"
type: concepto
tags: [render, determinismo, pdf, reportlab, fuentes, qr]
source: ["docs/spec/00-glossary.md", "docs/spec/03-requirements.md", "backend/apps/domain/rendering/", "backend/apps/domain/rendering/font_whitelist.py"]
---

# Renderizado determinista

**Propiedad**: la misma `(TemplateVersion, data_snapshot)` produce **byte a byte** el
mismo PDF y el mismo `pdf_sha256`. Es lo que permite verificar que un certificado no
fue alterado (RNF-03, glosario).

## Qué lo garantiza

- **Fuentes embebidas con subset fijo.** Solo se usan fuentes de la lista blanca de
  `domain/rendering/font_whitelist.py` (Helvetica, Times-Roman, Courier y sus estilos
  negrita y cursiva). Otra fuente lanza `DomainError` con código `font_not_allowed`.
- **Sin fechas de creación en metadatos** del PDF.
- **Orden de capas determinista**: los placements se dibujan por `z_index` y luego por `id`.
- **Sin aleatoriedad** en el orden de campos.

## Piezas del motor (domain/rendering)

| Pieza | Función |
|---|---|
| `rendering_service.py` (`RenderingService.render`) | Orquesta el render de un certificado. |
| `composers/reportlab_composer.py` | Dibuja con ReportLab (plantilla normal). |
| `composers/overlay_composer.py` | Superpone sobre un PDF ya firmado o presigned (pypdf). |
| `composers/metadata.py` | Metadatos del PDF sin fechas variables. |
| `renderers/text.py`, `date.py`, `number.py` | Formatean cada tipo de dato. |
| `paragraph_formatter.py` | Alineación, overflow, prefijo, sufijo, mayúsculas y `date_format`. |
| `qr_injector.py` | Inserta el QR en el placement de `AssetKind.QR`. |
| `renderer_registry.py` | Registro de renderers por `FieldDataType`. |

Elección de composer (ADR-005): ReportLab dibuja y pypdf compone. Las plantillas con
`pdf_presigned=true` usan `OverlayComposer`, y los `ImagePlacement` con
`only_if_presigned_false=true` no se aplican en ellas.

## Relacionado
- [[conceptos/motor-de-render-reportlab-pypdf]] · [[conceptos/snapshot-congelado]] · [[conceptos/versionado-de-plantillas]]
- [[entidades/paragraph-format]] · [[entidades/field-placement]]
