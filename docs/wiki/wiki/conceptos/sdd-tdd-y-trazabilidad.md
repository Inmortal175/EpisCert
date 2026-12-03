---
title: "SDD + TDD y trazabilidad"
type: concepto
tags: [sdd, tdd, trazabilidad, metodologia, pruebas, matriz]
source: ["AGENTS.md", "README.md", "backend/scripts/verify_traceability.py", "docs/traceability/matrix.md", "docs/traceability/iterations.md", "docs/spec/05-backlog.md"]
---

# SDD + TDD y trazabilidad

El proyecto se desarrolla con **Spec-Driven Development (SDD)** y **Test-Driven
Development (TDD)**. AGENTS.md lo declara obligatorio: no hay código de producción sin
spec ni sin prueba que falle primero.

## El ciclo

```
1. Spec      docs/spec/          RF/RNF/INV/US con su criterio de verificación
2. Rojo      backend/tests/      prueba que falla por la razón correcta
             frontend/tests/     (si es UI)
3. Verde     implementación mínima para que la prueba pase
4. Refactor  limpiar sin cambiar el comportamiento
```

Red → Green → Refactor, nunca al revés. Un commit por ciclo completo (spec + prueba +
implementación), y nunca con pruebas en rojo, salvo el commit inicial de pruebas.

## Cómo se engancha la trazabilidad

| Artefacto | Qué registra |
|---|---|
| `docs/spec/03-requirements.md` y `01-invariants.md` | Los IDs que existen (RF, RNF, INV). |
| `docs/traceability/matrix.md` | Qué prueba cubre cada ID. |
| Marcadores `@pytest.mark.rf/rnf/inv("ID")` | Vinculan una prueba con su ID. |
| `backend/scripts/verify_traceability.py` (`make verify`) | Falla si hay IDs sin matriz, IDs desconocidos en marcadores o filas huérfanas. |
| `docs/spec/05-backlog.md` | Estado de cada tarea `T-NNN`. |
| `docs/traceability/iterations.md` | Objetivo, resultado y evidencia por iteración. |

## Ejemplo: esta wiki (iteración 34)

1. **Spec**: se añadió RNF-45 (documentación navegable) en `03-requirements.md`.
2. **Matriz**: fila `RNF-45` → `backend/tests/unit/test_llm_wiki.py` y `frontend/tests/unit/wiki/routes.test.ts`.
3. **Rojo**: las pruebas fallaron porque la wiki no existía (9 pruebas de backend y 1 de frontend).
4. **Verde**: se escribieron las páginas hasta cubrir todos los RF, RNF, INV, ADR, endpoints OpenAPI, rutas de frontend y modelos ORM.
5. **Registro**: tareas T-214 y T-215 en el backlog, y sección de iteración 34.

## Comandos del proyecto

Todo corre en contenedores. El host solo tiene Docker y Git. Los targets del Makefile
son `make test`, `make test-unit`, `make test-integration`, `make verify`, `make lint`,
`make lint-imports`, `make fe-test`, `make fe-typecheck`. Ver [[sintesis/configuracion-y-operacion]].

## Relacionado
- [[fuentes/matriz-trazabilidad]] · [[fuentes/registro-iteraciones]] · [[fuentes/backlog]]
- [[conceptos/arquitectura-en-capas]] · [[sintesis/estado-del-proyecto]]
