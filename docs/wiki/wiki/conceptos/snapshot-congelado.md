---
title: "Snapshot congelado (data_snapshot)"
type: concepto
tags: [snapshot, emision, inmutabilidad, verificacion]
source: ["docs/adr/ADR-003-frozen-data-snapshot.md", "docs/spec/schemas/data_snapshot.schema.json", "backend/apps/application/issuance/snapshot.py"]
---

# Snapshot congelado (data_snapshot)

Cada `Certificate` guarda en `data_snapshot` (JSONB) una copia **congelada** de los
datos con que se emitió. Así el certificado puede re-renderizarse idéntico años
después, aunque cambien la persona, la inscripción o la plantilla (ADR-003).

## Forma (INV-08, autodescriptivo)

Según `docs/spec/schemas/data_snapshot.schema.json` (`additionalProperties: false`):

| Clave | Contenido |
|---|---|
| `values` | Valores resueltos: de `Person`, de `PersonEnrollment.row_data` y del sistema. |
| `template_version_id` | Qué versión de plantilla se usó. |
| `field_keys` | Lista de campos usados para dibujar el certificado. |
| `system_fields` | Campos del sistema: `issue_date` y `certificate_code`. |

`SnapshotBuilder.build` lo construye y `SnapshotBuilder.validate` lo valida contra el esquema.

## Por qué importa

- **Verificación**: junto con `pdf_sha256` permite comprobar que el PDF no cambió.
- **Re-render**: `rerender_certificates` reconstruye el PDF desde el snapshot, no desde datos vivos.
- **Auditoría**: se sabe con qué datos se emitió cada certificado.

## Qué NO es

No es un backup de la base de datos (glosario, [[fuentes/glosario-canonico]]). No se recalcula: si los datos de origen cambian, el certificado ya emitido no cambia.

## Relacionado
- [[conceptos/renderizado-determinista]] · [[conceptos/emision-por-lote]] · [[entidades/certificate]]
- [[fuentes/esquemas-json]] · [[fuentes/invariantes]]
