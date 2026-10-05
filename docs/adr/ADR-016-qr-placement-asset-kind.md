# ADR-016 — Placement del QR vía AssetKind.QR

**Estado**: Aceptado
**Fecha**: 2026-10-05
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: RF-10, RN-10.3, INV-07
**Controles ISO 27001**: No aplica directamente

---

## Contexto

RF-10 (RN-10.3) exige inyectar la imagen del QR "según un
`ImagePlacement`". Pero el E-R v3 (`docs/diagrams/er-v3.puml`) solo definía
`AssetKind = {signature, seal, logo}`, sin una forma de marcar el
`ImagePlacement` destinado al QR. Sin esa marca, `IssuanceService` no puede
saber dónde colocar el QR.

## Opciones consideradas

### Opción A — Añadir `AssetKind.QR`
- **Pro**: Reutiliza el modelo existente (`Asset` + `ImagePlacement`); el
  editor puede posicionar el QR como cualquier otra imagen.
- **Pro**: Coherente con RF-10 y con el editor (react-konva).
- **Contra**: El `Asset` de tipo QR es un marcador (su `uri` no se usa; la
  imagen se genera por emisión).
- **Veredicto**: ✅ Aceptada.

### Opción B — Columnas dedicadas en `TemplateVersion`
- **Pro**: Explícito.
- **Contra**: Rígido (un solo QR por versión, sin coordenadas relativas
  reutilizables) y duplica el modelo de placements.
- **Veredicto**: ❌ Rechazada.

### Opción C — Posición por defecto (bottom-right)
- **Pro**: Cero cambios de esquema.
- **Contra**: No permite al admin posicionar el QR; incumple RN-10.3.
- **Veredicto**: ❌ Rechazada.

## Decisión

**Se adopta la Opción A.** `AssetKind` incluye `QR = "qr"`. Un
`TemplateVersion` define un `ImagePlacement` cuyo `asset.kind == "qr"`.
`IssuanceService` localiza ese placement y superpone el QR generado en su
caja. El `uri` del `Asset` de tipo QR es un marcador y nunca se carga (el
QR se genera por emisión a partir del token).

## Consecuencias

### Positivas
- El admin posiciona el QR como cualquier imagen, con coordenadas
  relativas (ADR-002).
- El QR sigue siendo opaco y sin PII (INV-07, ADR-004).
- Sin cambios en el modelo de placements.

### Negativas
- El `Asset` de tipo QR es un marcador; hay que documentarlo.
- `IssuanceService` exige exactamente un placement QR; si falta →
  `DomainError("no_qr_placement")` (RN-09.6).

### Neutras
- `choices` no se enforcea en PostgreSQL; la migración solo actualiza el
  estado de Django.

## Implementación

- `apps/persistence/models/enums.py`: `AssetKind.QR`.
- Migración `0005_asset_kind_qr` (`AlterField`).
- `IssuanceService._qr_placement()` busca `image.asset.kind == "qr"` y
  `inject_qr()` superpone el PNG (RF-09, RN-09.5).
- `docs/diagrams/er-v3.puml`: `ASSET.kind ENUM(...,qr)`.

## Referencias

- `docs/spec/03-requirements.md` — RF-10 (RN-10.3), RN-09.6.
- `docs/spec/01-invariants.md` — INV-07.
- `docs/diagrams/er-v3.puml` — `ASSET`.
- `docs/diagrams/seq-issuance.puml` — generación e inyección del QR.
- ADR-004 — token opaco del QR.
- ADR-005 — motor de render e inyección.
