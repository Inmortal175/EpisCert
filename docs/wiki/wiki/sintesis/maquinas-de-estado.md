---
title: "Máquinas de estado"
type: sintesis
tags: [estados, transiciones, enrollment, person-enrollment, certificate, template-version]
source: ["backend/apps/persistence/models/enums.py", "docs/diagrams/states-enrollment.puml", "docs/diagrams/states-person-enrollment.puml", "docs/diagrams/states-certificate.puml", "docs/spec/00-glossary.md"]
---

# Máquinas de estado

Cuatro entidades tienen estados. Tres los guardan en una columna y uno lo deriva.
Los valores vienen de `backend/apps/persistence/models/enums.py`.

## Enrollment (promoción)

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> ready: mark-ready
  ready --> issuing: issue (guards US-04)
  issuing --> issued: lote terminado
  issued --> archived
  archived --> [*]
```

| Estado | Significado | Quién lo cambia |
|---|---|---|
| `draft` | Editable; se cargan participantes. | Creación. |
| `ready` | Lista para emitir. | `POST /enrollments/{id}/mark-ready` (RF-05). |
| `issuing` | Emisión en curso. | `IssuanceService.issue_batch`. |
| `issued` | Emisión terminada. | Al terminar el lote. |
| `archived` | Archivada. | Administración. |

## PersonEnrollment (inscripción)

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> issued: certificado creado
  pending --> error: fallo al emitir
  error --> pending: retry (RF-16)
  pending --> skipped: duplicado en el mismo Excel
```

| Estado | Significado |
|---|---|
| `pending` | Lista para emitir. |
| `issued` | Tiene `Certificate`. |
| `error` | Falló; mensaje en `error_message`. Reintentable. |
| `skipped` | Duplicada dentro del mismo Excel. Excluida de la unicidad (ADR-015). |

## Certificate (derivado, no almacenado)

```mermaid
stateDiagram-v2
  [*] --> issued: se crea el Certificate
  issued --> revoked: se crea CertificateRevocation
  revoked --> [*]
```

No hay columna `status`. Un certificado está `revoked` si existe su `CertificateRevocation`
([[conceptos/revocacion]]). No hay vuelta atrás: la revocación no se borra.

## TemplateVersion (publicación)

```mermaid
stateDiagram-v2
  [*] --> draft: create_version
  draft --> published: publish (published_at)
  published --> vigente: se activa al publicar (ADR-022)
  vigente --> published: activate otra versión (rollback)
```

- `draft`: editable. Sus placements y su PDF base se pueden cambiar.
- `published`: inmutable (INV-01). Trigger en base de datos.
- **Vigente** es una marca sobre `CertificateType.active_version`, no un estado de la versión.

## Relacionado
- [[entidades/enrollment]] · [[entidades/person-enrollment]] · [[entidades/certificate]] · [[entidades/template-version]]
- [[conceptos/emision-por-lote]] · [[conceptos/versionado-de-plantillas]]
- [[fuentes/invariantes]]
