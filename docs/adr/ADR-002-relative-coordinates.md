# ADR-002 — Coordenadas relativas (0–1) para placements

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: INV-03, RF-06 (RN-06.1), US-02, RNF-03, RNF-14
**Controles ISO 27001**: A.8.28 (validación de entradas / desarrollo seguro)

---

## Contexto

Cada `FieldPlacement` e `ImagePlacement` define **dónde** se dibuja un campo
o una imagen sobre el PDF de una `TemplateVersion`. Necesitamos elegir el
sistema de coordenadas, y esa elección afecta:

- La validez del placement (INV-03: ratios en [0,1] y sin exceder el lienzo).
- El render determinista (RNF-03: mismo input ⇒ mismo `pdf_sha256`).
- El editor visual del frontend (react-konva) y la previsualización.
- La portabilidad entre tamaños de página (A4, Letter, etc.) y DPI.

El PDF de la plantilla almacena `width_pt`, `height_pt` y `page_count`
(ver `docs/diagrams/er-v3.puml`, entidad `TEMPLATE_VERSION`). Los
placements deben posicionarse de forma que no dependan del tamaño exacto
de la página ni de la resolución del dispositivo que edita.

## Opciones consideradas

### Opción A — Coordenadas absolutas (puntos PDF / píxeles)
- **Pro**: Directo de usar al renderizar (sin conversión).
- **Contra**: Queda atado al tamaño de página; cambiar de A4 a Letter
  descoloca todo. Imposible validar "no se sale del lienzo" sin conocer
  `width_pt`/`height_pt` en cada inserción. El editor debe conocer el DPI.
- **Contra**: Dificulta un `CHECK` de base de datos simple.
- **Veredicto**: ❌ Rechazada.

### Opción B — Coordenadas relativas (ratios 0–1)
- **Pro**: Independientes del tamaño de página; el render convierte a
  puntos con `x_pt = x_ratio * width_pt`.
- **Pro**: Validables con `CHECK` en PostgreSQL y en `clean()` (INV-03).
- **Pro**: El mismo esquema sirve para el editor (react-konva), el backend
  y el JSON Schema compartido (`placement_box.schema.json`).
- **Contra**: Requiere conversión y redondeo determinista al renderizar.
- **Veredicto**: ✅ Aceptada.

### Opción C — Híbrida (relativas + snapshot de `width_pt`/`height_pt` por placement)
- **Pro**: Conserva ambas.
- **Contra**: Redundancia estructural (la página ya guarda sus dimensiones);
  contradice la regla del proyecto "si un estado es derivable, no se
  almacena" (`00-glossary.md`).
- **Veredicto**: ❌ Rechazada.

## Decisión

**Se adopta la Opción B.** Cada placement guarda:

- `page` (entero, 1-based).
- `x_ratio`, `y_ratio`, `w_ratio`, `h_ratio` en `[0,1]` (esquema
  `NUMERIC(6,5)`), relativos al ancho/alto de la página.
- `z_index` (entero) para el orden de capas (determinista).

Reglas (INV-03):

- `0 <= x_ratio <= 1`, `0 <= y_ratio <= 1`, `0 < w_ratio <= 1`,
  `0 < h_ratio <= 1`.
- `x_ratio + w_ratio <= 1` y `y_ratio + h_ratio <= 1` (no exceder el lienzo).

El enforcement es de **doble capa**:

1. **Base de datos** (`CHECK` en PostgreSQL): red de seguridad estructural.
2. **Dominio** (`FieldPlacement.validate_bounds()` / `ImagePlacement`): da
   `ValidationError` con códigos `ratio_out_of_bounds` y
   `placement_exceeds_canvas` (INV-03), testeable sin base de datos.

## Consecuencias

### Positivas
- Los placements funcionan sobre cualquier tamaño de página; cambiar el
  PDF de la plantilla no obliga a recolocar todo.
- Validación simple y expresable como `CHECK` + validación de dominio.
- Un único esquema compartido front/back
  (`docs/spec/schemas/placement_box.schema.json`), alineado con
  `PlacementBase` en `docs/api/openapi.yaml`.
- Aporta al render determinista (RNF-03): la conversión a puntos se hace
  con precisión fija, sin depender del dispositivo.
- Aporta a RNF-14 (portabilidad): el esquema no está atado a A4.

### Negativas
- El render debe convertir ratio → puntos con **redondeo determinista**
  (p. ej. `Decimal` con precisión fija) para no romper RNF-03.
- El editor debe convertir px de pantalla ↔ ratios al hacer zoom/pan.

### Neutras
- `z_index` define el orden de capas; en empate, se desempata por `id`
  para mantener el determinismo.

## Implementación

- Modelos `FieldPlacement` e `ImagePlacement` en
  `apps/persistence/models/` con los cinco campos y `CHECK`s.
- Validación pura en `apps/domain/` (`validate_bounds()`), invocada por
  `PlacementValidator` al crear/editar y al publicar (US-03).
- Conversión en render (`apps/domain/rendering/`):
  `x_pt = round(x_ratio * width_pt, N)` con `N` fijo; se ordena por
  `(z_index, id)`.
- Editor (react-konva): convierte px del canvas a ratios usando las
  dimensiones de la página renderizada.
- JSON Schema `placement_box.schema.json` valida el payload en el frontend
  y en tests de contrato.

## Referencias

- `docs/spec/01-invariants.md` — INV-03 (ratios válidos, no exceden canvas).
- `docs/spec/02-use-cases.md` — US-02 (diseño de plantilla), US-03 (publicar).
- `docs/spec/03-requirements.md` — RF-06 (RN-06.1), RNF-03, RNF-14.
- `docs/spec/schemas/placement_box.schema.json` — esquema compartido.
- `docs/api/openapi.yaml` — `PlacementBase`, `FieldPlacementWrite`, `ImagePlacementWrite`.
- `docs/diagrams/er-v3.puml` — `FIELD_PLACEMENT`, `IMAGE_PLACEMENT` (`CHECK x+w<=1`, `y+h<=1`).
- `docs/diagrams/class-v3.puml` — `FieldPlacement.validate_bounds()`, `ImagePlacement`.
- `docs/diagrams/activity-template.puml` — validación de bounds en el flujo de diseño.
- ADR-013 — validación pura en `domain`, ORM solo en `persistence`.
