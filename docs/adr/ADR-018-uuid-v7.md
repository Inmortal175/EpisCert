# ADR-018 — UUID v7 para nuevas entidades

**Estado**: Aceptado
**Fecha**: 2026-10-07
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: RNF-38, RF-21
**Controles ISO 27001**: A.8.11

---

## Contexto

Las entidades usan `UUIDModel` con **UUID v4** (aleatorio). Aunque evita la
enumeración, tiene mala **localidad de índice** (inserciones dispersas en el
B-tree de PostgreSQL) y no aporta orden temporal. Necesitamos un identificador
que sea (a) no secuencial en claro, (b) eficiente para índices, (c) ordenable
por tiempo para paginación/consultas.

## Opciones consideradas

### Opción A — Mantener UUID v4
- **Pro**: sin cambios; ya implementado.
- **Contra**: mala localidad de índice; sin orden temporal.
- **Veredicto**: ❌ Rechazada.

### Opción B — UUID v7 (time-ordered) ✅
- **Pro**: ordenable por tiempo (prefijo de timestamp); mejor localidad;
  sigue siendo un UUID (compatible con columnas y FKs existentes).
- **Contra**: expone un timestamp de alta resolución; requiere librería
  (Python 3.12 no trae `uuid7` nativo).
- **Veredicto**: ✅ Aceptada.

### Opción C — ULID
- **Pro**: ordenable por tiempo; más compacto en texto.
- **Contra**: no es UUID; rompe convención y herramientas de UUID.
- **Veredicto**: ❌ Rechazada.

### Opción D — bigint secuencial
- **Pro**: máxima localidad.
- **Contra**: enumerable; rompe anti-enumeración (RF-21); requiere cambiar el
  tipo de las PK/FK.
- **Veredicto**: ❌ Rechazada.

## Decisión

**UUID v7** para todas las entidades nuevas, implementado con la librería
**`uuid-utils`** (Rust, ~10× más rápida que `uuid6`, mantenida y con wheels
precompiladas para Linux/Mac/Windows).

Se mantiene el tipo de columna `UUID`; no se reescriben los IDs existentes.

**Estructura (RFC 9562)**: **48 bits** de timestamp UNIX en milisegundos + **74
bits aleatorios** (incluyendo 4 bits de versión = 7 y 2 bits de variante). El
orden viene del timestamp; la unicidad, de la parte aleatoria.

## Consecuencias

### Positivas
- Mejor localidad de índice y rendimiento de inserción.
- Orden lexicográfico ≈ orden temporal (paginación estable).
- Compatible con FKs y serializers existentes (sigue siendo UUID).

### Negativas
- Dependencia de `uuid-utils`.
- El timestamp de alta resolución queda codificado en el ID.

### Neutras — Privacidad
- El ID revela **un timestamp** (cuándo se creó el registro), no PII. La
  granularidad (~ms) y el rate limiting hacen el riesgo **bajo**. Aceptado y
  documentado.

## Implementación

- `apps/domain/ids.py::new_id()` normaliza siempre a `uuid.UUID` (stdlib):
  `uuid.UUID(bytes=uuid_utils.uuid7().bytes)`.
- `apps/persistence/models/base.py` (`UUIDModel`): `default = new_id`.
- `RF-21` (RN-21.1): actualizado a UUID v7.
- Test `test_uuid_v7_generated` (versión == 7 y monotonicidad aproximada).

## Migración

- **Dev**: reset de la base (los IDs de dev son desechables).
- **Prod**: sin datos → se aplica en el despliegue inicial; el `ALTER COLUMN ...
  SET DEFAULT` no reescribe filas existentes.

## Referencias
- RFC 9562 — UUID version 7.
- RNF-38, RF-21.
- `uuid-utils`: https://pypi.org/project/uuid-utils/
