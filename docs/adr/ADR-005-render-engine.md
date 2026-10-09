# ADR-005 — Motor de render: ReportLab + pypdf

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: RF-07, RF-09, INV-01, INV-08, RNF-03, RNF-14
**Controles ISO 27001**: No aplica directamente (corrección funcional)

---

## Contexto

El sistema debe generar el PDF de un certificado combinando:

1. El PDF de una `TemplateVersion` (posiblemente pre-firmado).
2. Los `FieldPlacement` con su `ParagraphFormat` (texto posicionado).
3. Los `ImagePlacement` (firma, sello, logo).
4. La imagen del QR de verificación, inyectada **antes** de calcular el
   `pdf_sha256` final (RF-09, RN-09.5/RN-09.6).

El render debe ser **determinista** (RNF-03): mismo
`(TemplateVersion, data_snapshot)` ⇒ mismo `pdf_sha256`, 100% de las veces.
El glosario (`docs/spec/00-glossary.md`) detalla las implicaciones:
fuentes embebidas con subset fijo, sin fechas de creación en metadatos,
orden de capas determinista y sin aleatoriedad.

Además, el render vive en `apps/domain/rendering/` y **no puede importar
Django** (ADR-013). Debe poder testearse sin base de datos.

`backend/pyproject.toml` ya declara `reportlab`, `pypdf`, `qrcode[pil]` y
`Pillow`.

## Opciones consideradas

### Opción A — ReportLab + pypdf
- **Pro**: Posicionamiento absoluto de precisión (exactamente lo que
  necesitan los placements en puntos PDF).
- **Pro**: Python puro, sin binarios de navegador; corre en `domain`.
- **Pro**: `pypdf` permite **superponer** contenido sobre un PDF existente
  (plantillas pre-firmadas) y fusionar el QR.
- **Pro**: El determinismo es controlable (fuentes embebidas, metadatos
  fijos, `rl_config.invariant`).
- **Contra**: API de bajo nivel; hay que implementar overflow
  (clip/shrink/wrap) y wrapping a mano.
- **Veredicto**: ✅ Aceptada.

### Opción B — WeasyPrint (HTML/CSS → PDF)
- **Pro**: Layout con CSS, más cómodo para flujo de texto.
- **Contra**: Posicionamiento absoluto sobre un PDF existente es torpe;
  no está pensado para "estampar" sobre una plantilla pre-firmada.
- **Contra**: Depende de librerías nativas (Pango/Cairo) y su salida es
  menos controlable byte-a-byte.
- **Veredicto**: ❌ Rechazada.

### Opción C — Chromium headless (Playwright) para imprimir a PDF
- **Pro**: HTML/CSS completo; buen soporte tipográfico.
- **Contra**: Navegador headless pesado; introduce fuentes del sistema y
  metadatos no deterministas (fechas, IDs) → riesgo para RNF-03.
- **Contra**: No encaja en `domain` puro; complica el despliegue.
- **Veredicto**: ❌ Rechazada.

### Opción D — Solo ReportLab (sin pypdf)
- **Pro**: Una sola dependencia.
- **Contra**: No permite superponer sobre el PDF de una plantilla
  pre-firmada ni fusionar el QR con comodidad.
- **Veredicto**: ❌ Rechazada.

## Decisión

**Se adopta la Opción A: ReportLab (dibujo) + pypdf (composición/overlay).**

Se exponen dos implementaciones tras una misma interfaz `PdfComposer`
(`docs/diagrams/class-v3.puml`):

- **`ReportLabComposer`**: para plantillas no pre-firmadas
  (`pdf_presigned = false`). Crea el contenido (campos + imágenes) con
  ReportLab sobre el tamaño de página de la `TemplateVersion`.
- **`OverlayComposer`**: para plantillas pre-firmadas
  (`pdf_presigned = true`). Usa `pypdf` para superponer los campos sobre
  el PDF existente, sin alterar el diseño de fondo.

La inyección del QR se hace con `pypdf` sobre el PDF ya compuesto; luego se
recalcula `pdf_sha256` (RF-09, RN-09.5). Si la inyección falla, el
`PersonEnrollment` pasa a `error`; **no** se emite un certificado sin QR
(RN-09.6).

El render es **puro**: recibe `(template_version, data_snapshot,
image_placements)` y devuelve `bytes`. No consulta la BD.

> **Enmienda (Iteración 21, RF-09 RN-09.9):** la **emisión** ahora conserva el
> PDF de la plantilla como fondo (usa `OverlayComposer`) aunque
> `pdf_presigned=false`; si el fondo no es recuperable, degrada a
> `ReportLabComposer`. El flag `pdf_presigned` sigue controlando si se dibujan
> las imágenes `only_if_presigned_false`. El determinismo no cambia.

## Consecuencias

### Positivas
- Posicionamiento exacto de campos e imágenes (encaja con ADR-002).
- Superposición sobre plantillas pre-firmadas sin perder el diseño.
- Sin dependencia de navegador; despliegue simple.
- Testeable sin Django (INV-08: re-render con el snapshot).
- El determinismo es alcanzable con medidas concretas (abajo).

### Negativas
- Hay que implementar overflow (`clip`, `shrink`, `wrap`) y wrapping
  manualmente (RF-07, RN-07.2).
- La gestión de fuentes (whitelist, subset, embedding) es responsabilidad
  nuestra (RN-07.3).
- El determinismo exige disciplina: cualquier metadato variable rompe
  RNF-03.

### Neutras
- `PdfComposer` es una abstracción; se podría añadir otro motor sin tocar
  `IssuanceService`.

## Implementación

- `apps/domain/rendering/` (puro, sin Django):
  `RenderingService`, `RendererRegistry`, `FieldRenderer`
  (`TextRenderer`, `DateRenderer`, `NumberRenderer`), `PdfComposer`
  (`ReportLabComposer`, `OverlayComposer`).
- `apps/domain/qr/`: generación del token y de la imagen QR
  (`qrcode` + `Pillow`); la imagen se inyecta con `pypdf`.
- Medidas de determinismo (RNF-03):
  - Fuentes de una **lista blanca** empaquetadas en el repo y embebidas con
    subset fijo (RN-07.3).
  - `rl_config.invariant = 1` y metadatos del PDF fijados a constante
    (`Title`, `Author`, `Subject`, `Creator`, `Producer`, `CreationDate`,
    `ModDate`).
  - Orden de dibujo por `(z_index, id)` (ADR-002).
  - Conversión ratio → puntos con redondeo de precisión fija (ADR-002).
  - Sin UUIDs ni timestamps embebidos en el contenido.
- Overflow según `ParagraphFormat.overflow`:
  `clip` recorta, `shrink` reduce el font antes de desbordar, `wrap`
  reparte en varias líneas.
- Flujo: componer PDF → calcular `pdf_sha256` → generar QR → inyectar QR
  con `pypdf` → recalcular `pdf_sha256` final → persistir.
- El PDF resultante se guarda vía `StorageAdapter` (ADR-006).

## Referencias

- `docs/spec/03-requirements.md` — RF-07 (RN-07.1..3), RF-09 (RN-09.4..6), RNF-03.
- `docs/spec/00-glossary.md` — "Renderizado determinista".
- `docs/spec/01-invariants.md` — INV-01, INV-08.
- `docs/diagrams/class-v3.puml` — `PdfComposer`, `ReportLabComposer`,
  `OverlayComposer`, `FieldRenderer`, `RendererRegistry`.
- `docs/diagrams/component.puml` — paquete "Rendering (dominio puro)".
- `docs/diagrams/activity-issuance.puml` — composición, QR y hash final.
- `docs/diagrams/seq-issuance.puml` — llamada a `RenderingService.render(...)`.
- `backend/pyproject.toml` — `reportlab`, `pypdf`, `qrcode[pil]`, `Pillow`.
- ADR-002 — coordenadas relativas y redondeo determinista.
- ADR-013 — rendering puro en `domain`, sin Django.
