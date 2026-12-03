---
title: "Motor de render (ReportLab + pypdf)"
type: concepto
tags: [render, reportlab, pypdf, pdf, composer]
source: ["docs/adr/ADR-005-render-engine.md", "docs/diagrams/class-v3.puml", "backend/apps/domain/rendering/composers/"]
---

# Motor de render (ReportLab + pypdf)

Los certificados se generan con dos librerías, cada una en su papel (ADR-005):

- **ReportLab** dibuja el texto y las formas sobre una página nueva.
- **pypdf** compone: superpone ese dibujo sobre el PDF base de la plantilla.

Ambas quedan detrás de una interfaz de dominio, `PdfComposer`, con dos
implementaciones:

| Composer | Archivo | Cuándo se usa |
|---|---|---|
| `ReportlabComposer` | `domain/rendering/composers/reportlab_composer.py` | Plantilla normal: dibuja todo. |
| `OverlayComposer` | `domain/rendering/composers/overlay_composer.py` | Plantilla `pdf_presigned=true`: solo superpone campos sobre un PDF ya firmado. |

Los `ImagePlacement` con `only_if_presigned_false=true` se omiten en las plantillas
presigned.

## Relacionado
- [[conceptos/renderizado-determinista]] (cómo se hace repetible)
- [[conceptos/coordenadas-relativas]] (de ratios a puntos)
- [[conceptos/versionado-de-plantillas]] · [[entidades/template-version]]
