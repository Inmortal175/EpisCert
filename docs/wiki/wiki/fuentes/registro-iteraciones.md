---
title: "Registro de iteraciones"
type: fuente
tags: [iteraciones, historial, evidencia, TDD]
source: ["docs/traceability/iterations.md"]
---

# Registro de iteraciones

Fuente: `docs/traceability/iterations.md` (721 líneas). Documenta **qué se hizo, por
qué y con qué evidencia** en cada iteración. Cada sección tiene objetivo, entregado,
resultado, decisión y commit o tarea del backlog.

## Fases previas

Fase 0 (bootstrap Django + Docker), A (corrección de arquitectura, diagramas
PDF, `.obsidian/` ignorado, ADR-012), B (fechas de ADR y ADR-001..008 inferidos y
aceptados). Detalle en la tabla de la fuente.

## Iteraciones

Las iteraciones 1 a 33 están cerradas. Resumen de hitos:

- **Iteración 1**: 16 modelos, constraints, triggers (INV-01 e INV-09). Ver [[sintesis/modelo-de-datos]].
- **Iteraciones 2 a 7**: métodos de dominio, ingesta Excel, versionado y validación de placements, render y QR, endpoints admin, verificación pública.
- **Iteraciones 8 a 33**: frontend, email, búsqueda pública, editor Canva, rollback de versión, branding, responsive y rediseño público.
- **Corrección SMTP (T-121)**: el envío usa las credenciales guardadas (`build_smtp_connection`), no la configuración global de Django. Ver [[conceptos/envio-de-email]].
- **Iteración 33**: z-index de la tarjeta de búsqueda, con prueba roja primero.

## Convenciones de actualización

1. Al cerrar una tarea, su estado pasa a `done` en el backlog.
2. Al cerrar una iteración, se actualiza la tabla de progreso y se agrega una sección aquí.
3. Las decisiones se registran como ADR; la deuda técnica como `TODO(iter-N)` en el código.

## Relacionado
- [[fuentes/backlog]]
- [[fuentes/matriz-trazabilidad]]
- [[conceptos/sdd-tdd-y-trazabilidad]]
