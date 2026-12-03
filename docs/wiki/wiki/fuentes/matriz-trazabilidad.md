---
title: "Matriz de trazabilidad"
type: fuente
tags: [trazabilidad, matriz, pruebas, evidencia, SDD]
source: ["docs/traceability/matrix.md", "docs/spec/03-requirements.md"]
---

# Matriz de trazabilidad

Fuente: `docs/traceability/matrix.md`. Mapea cada requisito (`RF`, `RNF`) e
invariante (`INV`) con evidencia verificable. La consume
`backend/scripts/verify_traceability.py` (`make verify`), que falla si:

1. Un RF, RNF o INV declarado en `docs/spec/` no aparece en la matriz.
2. Un marcador `@pytest.mark.rf/rnf/inv` referencia un ID que no está en la spec.
3. La matriz contiene un ID desconocido.

## Tipos de evidencia

| Tipo | Significado |
|---|---|
| `test` | Prueba de backend (`pytest`). |
| `e2e` | Prueba end-to-end (Playwright). |
| `unit-fe` | Prueba unitaria de frontend (Vitest). |
| `ci` | Verificado por CI o por configuración. |
| `inspect` | Verificado por inspección o diseño. |
| `gap` | Pendiente o no implementado (deuda declarada). |

## Estado documentado

- La matriz tiene una fila por RF-01..RF-23 y RNF-01..RNF-45 (RNF-45 añadido con esta wiki).
- **Gaps declarados**: RNF-36 (cifrado de PDFs sensibles, no implementado en v1).
- Operativos (`inspect`): RNF-20 (mapeo ISO 27001), RNF-26 (alertas), RNF-27 (TLS), RNF-28 (secretos), RNF-37 (retención).
- Cada RNF-NN de esta wiki se verifica con la prueba de [[conceptos/sdd-tdd-y-trazabilidad]].

## Dónde se explica cada cosa
- Requisitos: [[fuentes/requisitos-funcionales]], [[fuentes/requisitos-no-funcionales]].
- Iteraciones con evidencia: [[fuentes/registro-iteraciones]].
- Estado general: [[sintesis/estado-del-proyecto]].

## Relacionado
- `docs/spec/03-requirements.md`, Parte D: matriz OBJ ↔ RF ↔ RNF ↔ US ↔ INV.
