# ADR-019 — Autogeneración de códigos de CertificateType

**Estado**: Aceptado
**Fecha**: 2026-10-07
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: RF-01, INV-11
**Controles ISO 27001**: A.8.11

---

## Contexto

Hoy el `code` del `CertificateType` se ingresa a mano, lo que produce errores
tipográficos y colisiones. Se requiere un código **legible, único y
autogenerado** por el servidor, con formato `CT-{YYYY}-{NNNN}` y **secuencia
anual**.

## Opciones consideradas

### Opción A — `code` como input manual
- **Pro**: control total del administrador.
- **Contra**: errores y colisiones; requiere validación y normalización.
- **Veredicto**: ❌ Rechazada.

### Opción B — Secuencia global
- **Pro**: simple (`nextval` de una única secuencia).
- **Contra**: no reinicia por año; el `NNNN` crece indefinidamente.
- **Veredicto**: ❌ Rechazada (no cumple el formato anual).

### Opción C — Tabla por año `CertificateTypeSequence(year, last_value)` ✅
- **Pro**: reinicio anual natural; `SELECT ... FOR UPDATE` elimina race
  conditions; auditable.
- **Contra**: una tabla extra.
- **Veredicto**: ✅ Aceptada.

### Opción D — UUID corto / hash
- **Pro**: sin coordinación.
- **Contra**: no legible para humanos; sin noción de año/secuencia.
- **Veredicto**: ❌ Rechazada.

## Decisión

**Opción C**. `code = CT-{YYYY}-{NNNN}` con:

- Tabla `CertificateTypeSequence(year SMALLINT PRIMARY KEY, last_value INTEGER)`.
- Año = **año de creación** del `CertificateType` (en **UTC** para
  determinismo).
- `CertificateTypeService.create()` en una transacción:
  1. `INSERT ... ON CONFLICT DO NOTHING` de la fila del año (si no existe).
  2. `SELECT last_value FROM CertificateTypeSequence WHERE year=:year FOR UPDATE`.
  3. `last_value += 1`.
  4. Formatear `CT-{year}-{last_value:04d}`.
- `UniqueConstraint(fields=["code"])` como red de seguridad; **retry** ante
  colisión de carrera.
- El `code` es **inmutable** y el serializer de escritura **no** lo acepta (si
  llega, se ignora sin error).

### Race condition en el año nuevo

Al iniciar un año, dos requests concurrentes pueden intentar crear la fila
`CertificateTypeSequence(year=new)` a la vez. Solución:

1. `INSERT ... ON CONFLICT (year) DO NOTHING` (idempotente).
2. `SELECT ... FOR UPDATE` (serializa el incremento).
3. `last_value += 1` y formateo.

Así solo una transacción crea la fila y las demás la reutilizan; el `FOR UPDATE`
garantiza incrementos sin colisión.

## Consecuencias

### Positivas
- Sin race conditions ni colisiones prácticas.
- Código legible y estable para referencias humanas y auditoría.
- Reinicio anual limpio.

### Negativas
- Una tabla y una transacción con lock por creación (volumen bajo, sin impacto).

### Neutras
- `CertificateTypeRead` expone `code`; `CertificateTypeWrite` no lo incluye.

## Implementación

- Nuevo modelo `CertificateTypeSequence` (migración `0007`).
- `DjangoCertificateTypeRepository.create_with_generated_code()` (persistence,
  usa `get_or_create` + `select_for_update` + retry) y
  `CertificateTypeService.create()` (application, vía registry para respetar
  ADR-013).
- `CertificateTypeWriteSerializer` sin campo `code`.
- Tests: `test_create_certificate_type_generates_code`,
  `test_create_certificate_type_ignores_client_code`,
  `test_certificate_type_code_immutable`,
  `test_certificate_type_code_sequence_resets_annually`.

## Migración

- Nueva tabla (migración aditiva). Los `code` existentes en dev se regeneran con
  reset; en prod sin datos no aplica.

## Referencias
- RF-01, INV-11, US-09, ADR-001 (convenciones de idioma/formato).
