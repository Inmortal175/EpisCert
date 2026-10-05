# ADR-015 — Índice único parcial en PersonEnrollment

**Estado**: Aceptado
**Fecha**: 2026-10-05
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: US-01, RF-04, INV-04
**Controles ISO 27001**: A.8.15 (logging), A.5.33 (protección de registros)

---

## Contexto

US-01 exige que una **fila duplicada dentro del mismo Excel** se registre
como un `PersonEnrollment` con `status=skipped` y motivo
`duplicate_in_excel`, **conservando la persona** ya resuelta. Pero INV-04
declara `UNIQUE(enrollment_id, person_id)`, lo que impide persistir una
segunda fila con la misma `(enrollment, person)`.

La restricción y la regla de negocio chocan: se necesita unicidad para
evitar duplicar personas en una promoción, pero también trazabilidad de
cada fila del Excel, incluidas las duplicadas.

## Opciones consideradas

### Opción A — `person=NULL` en las filas skipped
- **Pro**: Mantiene el `UNIQUE` intacto (Postgres admite varios `NULL`).
- **Contra**: Pierde la trazabilidad (no se sabe a qué persona
  correspondía la fila duplicada) y viola el anti-patrón "no `person=None`
  con DNI válido".
- **Veredicto**: ❌ Rechazada.

### Opción B — No crear `PersonEnrollment` para duplicados
- **Pro**: Cero cambios de esquema.
- **Contra**: Contradice US-01 ("se crea 1 PersonEnrollment con
  status=skipped") y pierde trazabilidad por fila.
- **Veredicto**: ❌ Rechazada.

### Opción C — Índice único parcial `WHERE status != 'skipped'`
- **Pro**: INV-04 sigue vigente para filas no-skipped.
- **Pro**: Las filas duplicadas se persisten como `skipped` conservando la
  persona (trazabilidad completa).
- **Pro**: PostgreSQL soporta índices únicos parciales de forma nativa.
- **Contra**: La unicidad deja de ser una restricción "simple"; hay que
  recordar la condición.
- **Veredicto**: ✅ Aceptada.

## Decisión

**Se adopta la Opción C.** `PersonEnrollment` define:

```python
UniqueConstraint(
    fields=["enrollment", "person"],
    condition=~Q(status="skipped"),
    name="uniq_enrollment_person_not_skipped",
)
```

- Dos filas **no-skipped** con la misma `(enrollment, person)` siguen
  produciendo `IntegrityError` (INV-04).
- Varias filas `skipped` pueden compartir `(enrollment, person)` (y
  también `person=NULL`).
- `DjangoPersonEnrollmentRepository.exists()` excluye `skipped`, alineado
  con el índice.

## Consecuencias

### Positivas
- Trazabilidad completa: una fila de Excel → un `PersonEnrollment`, incluso
  duplicada.
- INV-04 se mantiene para el caso que importa (evitar doble emisión).
- Cumple US-01 y el control ISO A.8.15.
- No se pierde la persona en la fila duplicada.

### Negativas
- La restricción de unicidad es condicional; debe documentarse para no
  asumir unicidad total.
- Las consultas que cuenten "inscripciones válidas" deben excluir
  `skipped`.

### Neutras
- `PersonEnrollment.person` sigue siendo nullable (ADR-014).

## Implementación

- Migración `0004_person_enrollment_unique_excluding_skipped`:
  `RemoveConstraint(uq_person_enrollment_enrollment_person)` +
  `AddConstraint(UniqueConstraint(..., condition=Q(status__ne='skipped'),
  name='uniq_enrollment_person_not_skipped'))`. Reversible.
- Modelo `apps/persistence/models/person_enrollment.py` con la restricción
  parcial.
- `docs/diagrams/er-v3.puml`, `docs/spec/00-glossary.md` y
  `docs/spec/01-invariants.md` (INV-04) actualizados.

## Referencias

- `docs/spec/02-use-cases.md` — US-01 (fila duplicada → skipped).
- `docs/spec/01-invariants.md` — INV-04.
- `docs/spec/00-glossary.md` — PersonEnrollment.
- `docs/diagrams/er-v3.puml` — `PERSON_ENROLLMENT`.
- ADR-014 — `person` nullable.
- ADR-013 — modelo en `persistence`; el servicio usa puertos.
