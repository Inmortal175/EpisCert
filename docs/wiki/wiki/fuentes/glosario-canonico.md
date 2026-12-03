---
title: "Glosario canónico"
type: fuente
tags: [glosario, terminologia, espanol, ingles]
source: ["docs/spec/00-glossary.md"]
---

# Glosario canónico

Fuente: `docs/spec/00-glossary.md`. Define los términos del dominio. Los nombres
canónicos están en inglés (los del código); la traducción al español es para la
documentación y la UI. Términos como *snapshot* o *placement* se quedan en inglés.

Cada entrada trae una sección **NO es** para evitar confusiones entre términos
parecidos. Estas son las distinciones que más importan:

| Término canónico | Español | Qué NO es |
|---|---|---|
| `Person` | Persona | No es el participante de un curso (eso es `PersonEnrollment`). |
| `CertificateType` | Tipo de certificado | No es una emisión (eso es `Certificate`) ni una promoción (`Enrollment`). |
| `FieldDefinition` | Definición de campo | No es la posición donde se dibuja (`FieldPlacement`). |
| `Template` | Plantilla | No es un PDF concreto (`TemplateVersion`). |
| `TemplateVersion` | Versión de plantilla | No es la plantilla lógica. |
| `Enrollment` | Promoción | No es la inscripción individual (`PersonEnrollment`) ni un lote de Excel (`EnrollmentBatch`). |
| `PersonEnrollment` | Inscripción de persona | No es un certificado. |
| `Certificate` | Certificado | No es la plantilla ni la inscripción. |
| `VerificationToken` | Token de verificación | No contiene datos del titular. |
| `CertificateRevocation` | Revocación | No es un cambio de estado: su existencia define `revoked`. |
| `AuditLog` | Auditoría | No es el log de aplicación (eso es infraestructura). |

## Términos transversales

- **Snapshot**: copia congelada de los datos con que se emitió un certificado (`Certificate.data_snapshot`). No es un backup de la base de datos. Ver [[conceptos/snapshot-congelado]].
- **Placement**: término genérico para `FieldPlacement` o `ImagePlacement`. Es un concepto, no una entidad.
- **Renderizado determinista**: misma `(TemplateVersion, data_snapshot)` produce el mismo PDF byte a byte y el mismo `pdf_sha256`. Ver [[conceptos/renderizado-determinista]].
- **Estado almacenado vs. derivado**: si un estado puede derivarse de otras filas, no se guarda. Regla central: el estado de `Certificate` (`issued`/`revoked`) se deriva de `CertificateRevocation`.

## Ciclos de vida que el glosario fija

- `Enrollment`: `draft → ready → issuing → issued → archived`.
- `PersonEnrollment`: `pending → issued`, `pending → error`, `pending → skipped`.
- `TemplateVersion`: `draft` (editable) → `published` (inmutable).
- `Template` y `CertificateType`: no se eliminan; el tipo se puede desactivar.

## Ejemplos de `FieldDefinition.source`

`person` (dni, full_name, email), `enrollment` (columnas del Excel en `row_data`),
`system` (`issue_date`, `certificate_code`), `literal` (texto fijo).

## Relacionado
- [[sintesis/modelo-de-datos]] — cómo se relacionan estos términos en la base.
- [[conceptos/convenciones-de-idioma]] — por qué el código está en inglés.
- [[fuentes/invariantes]] — reglas que refuerzan los términos.
