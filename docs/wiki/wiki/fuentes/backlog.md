---
title: "Backlog de tareas"
type: fuente
tags: [backlog, tareas, iteraciones, estado]
source: ["docs/spec/05-backlog.md"]
---

# Backlog de tareas

Fuente: `docs/spec/05-backlog.md`. Tabla de tareas `T-NNN` con origen (RF, RNF,
US, INV o ADR), iteración, estado (`pending`, `in_progress`, `done`, `blocked`,
`wontfix`) y dependencias. El progreso se resume por iteración.

## Estado general (al cierre de esta pasada)

- La tabla de progreso marca como `done` todas las tareas de las iteraciones 1 a 31,
  de las iteraciones 8.5 y 29, y de las post-MVP (total 190 `done`, 0 `pending`
  antes de esta iteración).
- Iteración 34 (wiki de la aplicación): cerrada. T-214 (spec, matriz y pruebas primero en rojo) y T-215 (wiki `docs/wiki/`) están en `done`.

Las iteraciones con más tareas fueron la 8 (frontend, 20) y la 29 (branding, 18).

## Convención de tareas

- ID `T-NNN` estable: no se reutiliza.
- Origen: el requisito o ADR que motiva la tarea.
- Dependencias: IDs de otras tareas o `—`.
- Al cerrar una tarea, su estado pasa a `done` de inmediato; al cerrar una
  iteración se actualiza la tabla de progreso.

## Temas de las iteraciones

| Iteración | Tema | Páginas relacionadas |
|---|---|---|
| 1 a 7 | Modelos, métodos de dominio, ingesta Excel, versionado de plantilla, render y QR, admin y verificación pública | [[conceptos/emision-por-lote]], [[conceptos/versionado-de-plantillas]] |
| 8 y 8.5 | Frontend y nuevos requisitos | [[sintesis/mapa-frontend]] |
| 9 y 11 | Envío por email y verificación por QR | [[conceptos/envio-de-email]] |
| 12 a 15 | Búsqueda pública, filtros, paginación | [[conceptos/verificacion-publica]] |
| 17 y 18 | Editor con estilo Canva y vista previa | [[sintesis/mapa-frontend]] |
| 19 | Versión vigente y rollback (ADR-022) | [[conceptos/versionado-de-plantillas]] |
| 20 a 27 | Participantes después de emitir, regenerar PDFs, confirmaciones y edición | [[conceptos/emision-por-lote]] |
| 29 | Tema visual configurable (ADR-024) | [[conceptos/branding-y-tema]] |
| 30 a 33 | Responsive, rediseño público y z-index | [[sintesis/mapa-frontend]] |
| 34 | Wiki de la aplicación (RNF-45) | [[sintesis/vision-general]] |

## Deuda declarada (notas del backlog)

La fuente incluye una sección de notas de deuda pendiente y un apartado de backlog
post-MVP (13 tareas, todas `done`). Ver [[sintesis/estado-del-proyecto]].

## Relacionado
- [[fuentes/registro-iteraciones]] — misma historia con evidencia por iteración.
- [[fuentes/matriz-trazabilidad]]
