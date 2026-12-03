---
title: "Esquemas JSON de la especificación"
type: fuente
tags: [esquemas, json-schema, snapshot, validacion]
source: ["docs/spec/schemas/", "backend/apps/application/issuance/schemas/data_snapshot.schema.json"]
---

# Esquemas JSON de la especificación

Carpeta `docs/spec/schemas/` con los contratos JSON que validan datos del dominio.
Son la fuente normativa de la forma de cada dato. Una copia de
`data_snapshot.schema.json` vive también en `backend/apps/application/issuance/schemas/`.

| Esquema | Valida | Explicado en |
|---|---|---|
| `data_snapshot.schema.json` | Estructura del snapshot de emisión, con `additionalProperties: false`. | [[conceptos/snapshot-congelado]] |
| `paragraph_format.schema.json` | Formato de párrafo de un campo (alineación, fuente, tamaño, color, overflow…). | [[entidades/paragraph-format]] |
| `placement_box.schema.json` | Caja de placement en coordenadas relativas (página, ratios). | [[conceptos/coordenadas-relativas]] |
| `row_data.schema.json` | Fila de datos crudos del Excel guardada en `PersonEnrollment.row_data`. | [[entidades/person-enrollment]] |
| `problem.schema.json` | Cuerpo de error RFC 7807. | [[conceptos/errores-rfc-7807]] |
| `catalog.json` | Catálogo de los esquemas anteriores. | — |

Nota: las descripciones de esta tabla se infieren del nombre de cada archivo y de su uso en la spec. El contenido de cada esquema no se resumió campo por campo.

## Relacionado
- [[fuentes/adr-indice]] — ADR-003 exige el snapshot autodescriptivo.
