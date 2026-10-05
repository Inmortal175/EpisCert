# ADR-014 — PersonEnrollment.person nullable

**Estado**: Aceptado
**Fecha**: 2026-10-05
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: US-01, RF-04, INV-04
**Controles ISO 27001**: A.8.15 (logging), A.5.33 (protección de registros)

---

## Contexto

El E-R v3 (`docs/diagrams/er-v3.puml`) declara
`PERSON_ENROLLMENT.person_id` como `FK` **NOT NULL**, y el modelo Django
lo reflejaba así. Sin embargo, US-01 exige crear un `PersonEnrollment`
con `status=error` o `status=skipped` para **todas** las filas del Excel,
incluidas aquellas en las que **no hay una Person resoluble**:

- Fila vacía (sin celdas mapeadas con valor).
- DNI ausente.
- DNI con formato inválido.

En esos tres casos no existe una `Person` a la que asociar la fila, pero
el sistema debe dejar constancia de qué pasó con cada fila del Excel.

## Opciones consideradas

### Opción A — Mantener `person` NOT NULL y no persistir esas filas
- **Pro**: Conserva el E-R intacto.
- **Contra**: Contradice US-01 ("se crea un PersonEnrollment con
  status=error"). Se pierde la trazabilidad por fila.
- **Veredicto**: ❌ Rechazada.

### Opción B — `person` nullable
- **Pro**: Cumple US-01 al pie de la letra: se crea un `PersonEnrollment`
  por cada fila, incluso las no resolubles.
- **Pro**: Trazabilidad completa y auditable de cada fila (A.8.15).
- **Pro**: No ensucia `Person` con identidades centinela.
- **Contra**: Consultas que requieran la persona deben usar `LEFT JOIN`;
  `person` puede ser `NULL`.
- **Veredicto**: ✅ Aceptada.

### Opción C — Person centinela por Enrollment
- **Pro**: Mantiene NOT NULL.
- **Contra**: Contamina la identidad única por DNI (INV-05) y confunde
  reportes; un centinela por Enrollment no es una persona.
- **Veredicto**: ❌ Rechazada.

## Decisión

**Se adopta la Opción B.** `PersonEnrollment.person` pasa a
`null=True, blank=True`. La restricción `UNIQUE(enrollment_id, person_id)`
se mantiene: PostgreSQL permite múltiples `NULL` en una columna única, de
modo que pueden coexistir varias filas no resueltas en un mismo Enrollment.

La `error_message` de cada fila registra el motivo (`empty_row`,
`dni_ausente`, `invalid_dni`, `required_field_missing:{key}`,
`duplicate_in_excel`).

## Consecuencias

### Positivas
- Trazabilidad completa: una fila de Excel → un `PersonEnrollment`.
- Cumple US-01 y el control ISO A.8.15 (logging).
- No se pierde información para el panel de auditoría.
- No se contamina `Person` con registros falsos.

### Negativas
- Las consultas que necesiten la persona deben usar `LEFT JOIN`
  (`select_related` no basta; usar `prefetch_related`/`isnull`).
- `person` es opcional en serializers y validaciones.

### Neutras
- INV-04 sigue vigente para filas con persona resuelta.
- El E-R conceptual y el glosario se actualizan para reflejar `NULL`.

## Implementación

- Migración `0003_person_enrollment_person_nullable`:
  `ALTER TABLE person_enrollment ALTER COLUMN person_id DROP NOT NULL`
  (vía `AlterField`; reversible a `SET NOT NULL`).
- Modelo `apps/persistence/models/person_enrollment.py`:
  `person = ForeignKey(..., null=True, blank=True)`.
- `docs/diagrams/er-v3.puml`: `person_id : UUID <<FK, NULL>>` + nota.
- `docs/spec/00-glossary.md`: entrada `PersonEnrollment` menciona `NULL`.

## Referencias

- `docs/spec/02-use-cases.md` — US-01 (carga de Excel, filas error/skipped).
- `docs/spec/01-invariants.md` — INV-04.
- `docs/spec/00-glossary.md` — PersonEnrollment.
- `docs/diagrams/er-v3.puml` — `PERSON_ENROLLMENT`.
- ADR-013 — modelo en `persistence`; el servicio usa puertos.
