---
title: "Estado del proyecto"
type: sintesis
tags: [estado, progreso, pruebas, cobertura, gaps]
source: ["README.md", "docs/spec/05-backlog.md", "docs/traceability/iterations.md", "docs/traceability/matrix.md", "docs/spec/03-requirements.md"]
---

# Estado del proyecto

Foto del proyecto al cierre de la iteración 34 (wiki de la aplicación).
Las cifras de pruebas y cobertura vienen del `README.md` del repositorio y no se
recalcularon en esta pasada; revisar `make test` y `make fe-test-coverage` para cifras actuales.

## Cifras (según README.md)

| Métrica | Valor declarado |
|---|---|
| Pruebas backend | 335 |
| Pruebas frontend unitarias | 222 |
| Pruebas E2E (Playwright) | 29 |
| Cobertura backend (`apps/`) | 92% (RNF-13) |
| Cobertura frontend | 87% (RNF-43, umbral 75%) |
| ADR | 24 |

## Backlog

- Iteraciones 1 a 31: cerradas. Tabla de progreso: 190 tareas `done`, 0 `pending` antes de la iteración 34 ([[fuentes/backlog]]).
- Iteración 34: wiki y RNF-45. Cerrada (T-214 y T-215 en `done`).

## Gaps y deuda declarados

| Ítem | Estado | Fuente |
|---|---|---|
| RNF-36 cifrado de PDFs sensibles | **gap**, no implementado en v1 | [[fuentes/matriz-trazabilidad]] |
| RNF-26 alertas de anomalías | `inspect`, operación | [[fuentes/matriz-trazabilidad]] |
| RNF-37 retención de datos | `inspect`, operación | [[fuentes/matriz-trazabilidad]] |
| Adaptador S3 (ADR-006) | no implementado | [[conceptos/almacenamiento-de-archivos]] |
| Celery (ADR-008) | fase 2; servicio `worker` opcional | [[conceptos/emision-por-lote]] |
| Revisión visual del z-index de búsqueda | pendiente de revisión en navegador (iteración 33) | [[fuentes/registro-iteraciones]] |
| Mejoras opcionales de tipos de certificado | lista en `IMPROVEMENTS.md` | [[fuentes/readme-agents-y-mejoras]] |

## Trazabilidad

- RF-01 a RF-23 y RNF-01 a RNF-45 tienen fila en la matriz. Los RF/RNF/INV declarados deben tener fila: `make verify` lo comprueba.
- Requisitos referenciados fuera de la spec (RF-24, INV-13, US-11): ver [[sintesis/inconsistencias-detectadas]].

## Relacionado
- [[conceptos/sdd-tdd-y-trazabilidad]] · [[fuentes/registro-iteraciones]] · [[sintesis/inconsistencias-detectadas]]
