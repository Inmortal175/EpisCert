---
title: "FieldDefinition (Definición de campo)"
type: entidad
tags: [entidad, modelo, campo, field-definition]
source: ["backend/apps/persistence/models/field_definition.py", "docs/spec/00-glossary.md", "backend/apps/persistence/models/enums.py"]
---

# `FieldDefinition` (Definición de campo)

Declaración de un campo que existe en un `CertificateType`. Dice **qué** dato lleva el
certificado y **de dónde** sale. **No dice dónde se dibuja**: eso es `FieldPlacement`.

**NO es** el valor concreto de un certificado (eso está en `data_snapshot`).

## Campos

| Campo | Tipo | Valores |
|---|---|---|
| `key` | texto ≤ 50 | Nombre lógico (`full_name`, `issue_date`…). |
| `label` | texto ≤ 100 | Etiqueta para la interfaz. |
| `source` | enum `FieldSource` | `person`, `enrollment`, `system`, `literal`. |
| `source_path` | texto ≤ 255, opcional | Ruta del dato dentro de la fuente (por ejemplo, columna del Excel). |
| `data_type` | enum `FieldDataType` | `text`, `number`, `date`, `bool`. |
| `required` | booleano | Si el dato es obligatorio para emitir. |

## Fuentes (`source`)

- `person`: viene de `Person` (`dni`, `full_name`, `email`).
- `enrollment`: viene de `PersonEnrollment.row_data` (columnas del Excel).
- `system`: lo genera el sistema (`issue_date`, `certificate_code`).
- `literal`: texto fijo.

## Restricciones

- `(certificate_type, key)` es único: `uq_field_definition_type_key`.
- Orden por defecto: `certificate_type_id`, `key`.

## Relacionado
- [[entidades/certificate-type]] · [[entidades/field-placement]]
- [[conceptos/carga-de-participantes-excel]] (campos `enrollment`) · [[conceptos/snapshot-congelado]]
- [[fuentes/requisitos-funcionales]] (RF-02)
