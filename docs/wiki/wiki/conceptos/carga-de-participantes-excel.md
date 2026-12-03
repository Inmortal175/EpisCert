---
title: "Carga de participantes desde Excel"
type: concepto
tags: [excel, ingesta, participantes, lote, enrollment, dedupe]
source: ["docs/spec/02-use-cases.md", "docs/adr/ADR-014-person-enrollment-nullable-person.md", "docs/adr/ADR-015-partial-unique-person-enrollment.md", "backend/apps/application/excel_ingestion/", "backend/apps/api/views/enrollment.py"]
---

# Carga de participantes desde Excel

La forma normal de llenar una promoción es subir un Excel con los participantes
(US-01, RF-04). El servicio `ExcelIngestionService`
(`backend/apps/application/excel_ingestion/`) lo procesa.

## Plantilla de Excel

`GET /enrollments/{id}/template.xlsx` genera el Excel vacío con las columnas que pide
el `CertificateType` (campos con `source = enrollment`). El administrador lo descarga
desde el botón `template-download-button`.

## Flujo de carga

1. `POST /enrollments/{id}/upload` recibe el archivo, que se valida antes de procesarlo (RNF-33).
2. Se calcula `file_sha256` y se crea un `EnrollmentBatch`. El hash evita procesar dos veces el mismo archivo.
3. `parser.py` lee cada fila y `report.py` lleva los contadores (`total_rows`, `ok_rows`, `error_rows`).
4. `resolver.py` (`PersonResolver.resolve`) hace **upsert** de `Person` por DNI (INV-05).
5. Cada fila genera un `PersonEnrollment` con `row_data` (la fila cruda) y `source_row`.
6. Si la fila no tiene DNI válido o está vacía, el `PersonEnrollment` se guarda con `person = NULL` (ADR-014).
7. Si la misma persona aparece dos veces en el mismo Excel, la segunda queda con `status = skipped` y la persona se conserva (ADR-015).
8. Los errores por fila se descargan en `GET /enrollments/{id}/batches/{batch_id}/errors.csv`.

## Seguridad del archivo

Sanitización del contenido Excel (RNF-33). La prueba `tests/integration/test_excel_ingestion.py` la cubre. Ver [[sintesis/seguridad-y-privacidad]].

## Agregar participantes

Las personas se agregan, editan o reintentan una a una con
`/enrollments/{id}/participants` y `/enrollments/{id}/person-enrollments/...`
(iteraciones 20, 25 y 27). `ParticipantService` gestiona esos casos.

## Estados que produce

`pending` (lista para emitir), `skipped` (duplicada en el mismo lote), `error`
(falló la emisión; reintentable). Ver [[sintesis/maquinas-de-estado]].

## Relacionado
- [[entidades/enrollment]] · [[entidades/enrollment-batch]] · [[entidades/person]] · [[entidades/person-enrollment]]
- [[conceptos/emision-por-lote]] · [[fuentes/casos-de-uso]] (US-01)
