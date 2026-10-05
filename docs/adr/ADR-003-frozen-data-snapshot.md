# ADR-003 — Snapshot de datos congelado en Certificate (no recalcular)

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: INV-08, RF-09 (RN-09.3), US-04, RNF-03, RNF-09
**Controles ISO 27001**: A.5.33 (protección de registros)

---

## Contexto

Un certificado emitido debe poder **re-renderizarse idéntico años después**,
aunque los datos de origen cambien. Los datos que alimentan un certificado
provienen de fuentes que mutan:

- `Person` (identidad) — no se actualiza automáticamente (US-01, A3), pero
  puede cambiar con el tiempo.
- `PersonEnrollment.row_data` — puede corregirse y reintentarse (RF-16).
- `Enrollment` — cambia de estado y `issue_date`.
- `TemplateVersion` — se publican nuevas versiones; los campos se
  re-colocan.

Si el render leyera datos vivos, un certificado emitido en 2025 podría
producir un PDF distinto en 2026 → se rompe la verificabilidad (OBJ-01) y
el determinismo (RNF-03, INV-08).

El glosario (`docs/spec/00-glossary.md`) define **Snapshot** como "copia
congelada de los datos usados para emitir un certificado, guardada en
`Certificate.data_snapshot`".

## Opciones consideradas

### Opción A — Recalcular desde datos vivos en cada render
- **Pro**: Cero almacenamiento adicional.
- **Contra**: El PDF cambia si cambian los datos → `pdf_sha256` deja de
  coincidir → certificado no verificable.
- **Contra**: Imposible re-renderizar idéntico (viola INV-08 y RNF-03).
- **Veredicto**: ❌ Rechazada.

### Opción B — Snapshot congelado en `Certificate.data_snapshot` (JSONB)
- **Pro**: El PDF depende solo de `(TemplateVersion, snapshot)`; ambos
  inmutables (INV-01 + INV-08).
- **Pro**: Re-render reproducible años después sin depender de la BD de
  origen.
- **Pro**: Trazabilidad legal: el snapshot es el registro de lo que se
  certificó.
- **Contra**: Costo de almacenamiento (un JSONB por certificado).
- **Veredicto**: ✅ Aceptada.

### Opción C — Guardar solo referencias (`person_enrollment_id` + `template_version_id`) y recomponer
- **Pro**: Mínimo almacenamiento.
- **Contra**: Recomponer exige leer datos vivos → mismo problema que A.
- **Contra**: No es autodescriptivo; no cumple INV-08.
- **Veredicto**: ❌ Rechazada.

## Decisión

**Se adopta la Opción B.** Cada `Certificate` guarda un `data_snapshot`
JSONB **autodescriptivo**, con exactamente estas claves
(`docs/spec/schemas/data_snapshot.schema.json`, `additionalProperties: false`):

- `template_version_id` (UUID): qué versión de plantilla lo produjo.
- `field_keys` (array de strings, único): los campos usados, en orden
  determinista.
- `system_fields` (objeto): al menos `issue_date` y `certificate_code`.
- `values` (objeto `field_key → valor`): los valores concretos resueltos
  (Person + `row_data` + sistema + literales).

El snapshot se construye en la emisión (US-04) y **nunca se recalcula**.
El render consume `(TemplateVersion, data_snapshot)` y no toca datos vivos.

El snapshot **no se expone** en endpoints públicos (RNF-06) ni completos en
los de administración (ver `openapi.yaml`, `CertificateRead`).

### Corrección post-emisión

Si un dato del titular está mal **después** de emitir el certificado, la
única vía de corrección es:

1. Revocar el `Certificate` (US-07, inserta `CertificateRevocation`).
2. Corregir los datos en `Person` y/o `PersonEnrollment`.
3. Re-emitir, lo cual crea un **nuevo** `Certificate` con un nuevo
   snapshot y un nuevo `pdf_sha256`.

El snapshot del `Certificate` original **NUNCA se modifica**. El
certificado original queda auditable para siempre (A.5.33).

Esto es intencional: modificar un certificado emitido rompería su
`pdf_sha256` y la verificación pública. La trazabilidad legal exige
inmutabilidad.

## Consecuencias

### Positivas
- Re-render byte-a-byte idéntico años después (INV-08 + RNF-03).
- La verificación pública no depende de los datos de origen.
- Trazabilidad legal completa de lo certificado (A.5.33, RNF-09).
- Permite reconstruir un certificado aunque se archive/borre el Excel de
  origen (RNF-37).
- `data_snapshot` es validable contra un JSON Schema único.

### Negativas
- Almacenamiento adicional por certificado.
- El esquema del snapshot debe evolucionar con cuidado: si se agregan
  claves obligatorias, hay que versionar el esquema para no romper
  snapshots antiguos.
- `certificate_code` debe generarse de forma determinista y quedar
  congelado en el snapshot (no regenerarse al re-renderizar).

### Neutras
- El snapshot incluye datos personales necesarios para el PDF; por eso se
  cifra en reposo (RNF-36) y se excluye de las respuestas públicas.

## Implementación

- `SnapshotBuilder.build(person_data, row_data, system_fields,
  template_version_id, field_keys)` en `apps/application/issuance/snapshot.py`
  (puro; testeable sin BD). Devuelve el dict con las cuatro claves.
- Validación del resultado contra
  `docs/spec/schemas/data_snapshot.schema.json` antes de persistir.
- Persistencia en `Certificate.data_snapshot` (JSONB) en
  `apps/persistence/models/`.
- `system_fields` se genera en la emisión: `issue_date` (fecha de emisión)
  y `certificate_code` (código estable, congelado).
- El re-render usa `SnapshotBuilder` invertido: solo lee el snapshot; no
  consulta `Person` ni `PersonEnrollment`.
- El campo `expires_at` se almacena **solo** en la columna
  `Certificate.expires_at`, **NO** dentro del snapshot. Razón: el snapshot
  contiene únicamente los datos que se imprimen en el PDF; `expires_at` es
  metadata del certificado (controla la vigencia de la verificación
  pública), no del documento impreso. Si un certificado se re-renderiza
  años después, `expires_at` se lee de la columna, no del snapshot.

## Referencias

- `docs/spec/01-invariants.md` — INV-08 (snapshot autodescriptivo), INV-01.
- `docs/spec/02-use-cases.md` — US-04 (emisión), US-06 (verificación por QR), US-07 (revocación).
- `docs/spec/03-requirements.md` — RF-09 (RN-09.3), RF-16, RNF-03, RNF-09, RNF-36, RNF-37.
- `docs/spec/schemas/data_snapshot.schema.json` — esquema del snapshot.
- `docs/diagrams/er-v3.puml` — `CERTIFICATE.data_snapshot : JSONB`.
- `docs/diagrams/class-v3.puml` — `Certificate.data_snapshot`,
  `PersonEnrollment.snapshot(fields)`, `IssuanceService`.
- `docs/diagrams/seq-issuance.puml` — construcción del snapshot en la emisión.
- ADR-013 — snapshot puro en `application`/`domain`; JSONB solo en `persistence`.
