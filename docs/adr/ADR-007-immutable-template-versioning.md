# ADR-007 — Versionado de plantillas: inmutable post-publicación

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: INV-01, RF-08, US-02, US-03, RNF-03, RNF-09
**Controles ISO 27001**: A.5.33 (protección de registros)

---

## Contexto

Un `Certificate` referencia exactamente una `TemplateVersion` y un
`data_snapshot` (ADR-003). Para que el certificado sea **verificable y
re-renderizable idéntico** años después (RNF-03, INV-08), el diseño de la
plantilla usada no puede cambiar. Si se pudiera editar una versión ya
publicada, un certificado emitido dejaría de coincidir con su
`pdf_sha256`.

El glosario (`docs/spec/00-glossary.md`) define `TemplateVersion` como
"la unidad inmutable de diseño" con ciclo `draft → published`, y `Template`
como el agrupador de versiones. INV-01 exige que, una vez publicado, sus
`FieldPlacement` e `ImagePlacement` no se puedan modificar ni eliminar, y
que publicar dos veces falle.

## Opciones consideradas

### Opción A — Versiones mutables con tabla de historial
- **Pro**: Se edita "la misma" versión.
- **Contra**: El certificado apunta a una versión que puede cambiar; el
  historial hay que resolverlo en cada render. Rompe la verificabilidad.
- **Veredicto**: ❌ Rechazada.

### Opción B — Versiones inmutables + clonado para cambios
- **Pro**: Una versión publicada nunca cambia; el certificado queda
  anclado a un diseño congelado.
- **Pro**: Modelo mental simple: para cambiar, se clona y se crea una
  versión nueva.
- **Pro**: Enforcement verificable en dos capas (dominio + trigger).
- **Contra**: Cada edición genera una versión nueva (crece el histórico).
- **Veredicto**: ✅ Aceptada.

### Opción C — Versionado silencioso (editar y subir el número)
- **Pro**: Sin fricción para el admin.
- **Contra**: El número cambia "por detrás"; los certificados ya emitidos
  quedan ambiguos y no hay forma de saber qué diseño se usó.
- **Veredicto**: ❌ Rechazada.

## Decisión

**Se adopta la Opción B.** Reglas:

- `TemplateVersion.published_at` nulo ⇒ **draft** (editable).
- `TemplateVersion.published_at` no nulo ⇒ **publicada** e **inmutable**.
- Publicar exige **≥ 1 `FieldPlacement`**; si no, `DomainError` con
  `template_has_no_placements` (US-03, RN-08.1).
- Publicar dos veces lanza `DomainError` con `version_already_published`
  (INV-01, RN-08.2).
- Tras publicar, cualquier `INSERT`/`UPDATE`/`DELETE` sobre
  `FieldPlacement`, `ImagePlacement` (y su `ParagraphFormat` asociado)
  lanza `DomainError` con `immutable_after_publish` (INV-01, RN-08.3).
- Para cambiar el diseño: se **clona** la última versión publicada
  (`Template.new_version()`), con `published_at = NULL` y
  `version + 1`; los placements se **duplican** (copia profunda). Editar
  la copia no afecta a la publicada (US-02, A3, RN-06.3).
- `UNIQUE(template_id, version)` garantiza numeración sin colisiones.

El enforcement es de **doble capa**:

1. **Dominio**: `TemplateVersion.publish()` y `_assert_editable()`.
2. **PostgreSQL**: trigger que bloquea mutaciones de placements cuando su
   `TemplateVersion` está publicada (red de seguridad; ningún camino,
   ni ORM crudo, puede saltárselo).

## Consecuencias

### Positivas
- Certificados verificables y re-renderizables de por vida (RNF-03,
  INV-08).
- Trazabilidad legal del diseño exacto usado (A.5.33, RNF-09).
- Modelo mental claro para el admin: draft editable / publicado congelado.
- El enforcement en BD cubre también scripts y `bulk_update`.

### Negativas
- Cada corrección de diseño crea una versión nueva; el histórico crece
  (aceptable; los PDFs de draft se limpian por retención, RNF-37).
- El clonado debe copiar profundamente placements y `ParagraphFormat`.
- La UI debe listar versiones y dejar claro cuál está publicada.

### Neutras
- Publicar registra `AuditLog(action="template_version_published")`.
- Una versión publicada no se elimina; solo se pueden eliminar drafts
  (US-02, A4).

## Implementación

- Modelos en `apps/persistence/models/`:
  - `TemplateVersion` con `published_at` (`NULL` = draft) y
    `UNIQUE(template_id, version)`.
  - `Template.new_version()` clona la última publicada (copia profunda).
- Dominio (`apps/domain/`):
  - `TemplateVersion.publish()`: bloqueo `SELECT ... FOR UPDATE`, valida
    no publicada, exige ≥1 `FieldPlacement`, revalida INV-03/INV-09,
    fija `published_at`.
  - `_assert_editable()` / `is_editable()` invocados desde
    `FieldPlacement.save()/delete()` y `ImagePlacement`.
- Migración con trigger PostgreSQL:
  - `BEFORE INSERT/UPDATE/DELETE` en `field_placement`,
    `image_placement`, `paragraph_format`: si la `TemplateVersion` padre
    tiene `published_at IS NOT NULL`, `RAISE EXCEPTION` con `ERRCODE`
    `P0001` y mensaje `immutable_after_publish`.
  - Mapeo a `DomainError`: Django captura `IntegrityError`, busca
    `immutable_after_publish` en el mensaje y relanza
    `DomainError(code="immutable_after_publish")`; la API responde 409 con
    `Problem` RFC 7807.
- API (`docs/diagrams/seq-publish.puml`): `POST
  /template-versions/{id}/publish`; errores 409 con `Problem` RFC 7807.
- Auditoría al publicar. Clonar una versión **no** genera `AuditLog` (es
  preparatorio); si se quiere trazabilidad de clones, añadir
  `AuditLog(action="template_version_cloned")` es opcional.

## Referencias

- `docs/spec/01-invariants.md` — INV-01 (inmutabilidad post-publicación).
- `docs/spec/02-use-cases.md` — US-02 (A3 clonar), US-03 (publicar).
- `docs/spec/03-requirements.md` — RF-08 (RN-08.1..3), RF-06 (RN-06.3), RNF-03, RNF-09.
- `docs/diagrams/er-v3.puml` — `TEMPLATE_VERSION.published_at`, `UNIQUE(template_id, version)`.
- `docs/diagrams/class-v3.puml` — `Template.new_version()`, `TemplateVersion.publish()`,
  `is_editable()`, `_assert_editable()`.
- `docs/diagrams/seq-publish.puml` — `SELECT ... FOR UPDATE`, `published_at`, trigger.
- `docs/diagrams/activity-template.puml` — congelar versión y bloquear mutaciones.
- ADR-002 — placements validados (INV-03/INV-09) antes de publicar.
- ADR-003 — el snapshot referencia `template_version_id` congelado.
- ADR-005 — el render usa la `TemplateVersion` publicada.
- ADR-013 — validación en `domain`; trigger en `persistence`.
