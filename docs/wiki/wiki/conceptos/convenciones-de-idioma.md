---
title: "Convenciones de idioma"
type: concepto
tags: [idioma, convenciones, espanol, ingles, i18n]
source: ["docs/adr/ADR-001-language-conventions.md", "AGENTS.md", "docs/spec/00-glossary.md", "frontend/messages/es-PE.json", "frontend/i18n/request.ts"]
---

# Convenciones de idioma

ADR-001 fija la regla (opción C):

| Qué | Idioma | Ejemplo |
|---|---|---|
| Código: clases, variables, funciones, tablas, columnas, enums, claves JSON, nombres de pruebas | **inglés** | `CertificateType`, `issue_batch`, `test_issue_batch_when_…` |
| Mensajes de UI, errores de dominio, documentación | **español latinoamericano** | "Certificado revocado", `DomainError` con mensaje en español |
| Términos técnicos sin traducción precisa | se quedan en **inglés** | *snapshot*, *placement*, *render* |

La interfaz está en español de Perú (`frontend/messages/es-PE.json`) y RNF-17 lo exige
para toda la UI. Las traducciones se cargan por `frontend/i18n/request.ts`.

## Relación con el glosario
El glosario canónico ([[fuentes/glosario-canonico]]) guarda el nombre en inglés y la
traducción al español. Esta regla también aplica a esta wiki: los identificadores
técnicos van en inglés y la prosa en español.

## Relacionado
- [[conceptos/errores-rfc-7807]] · [[conceptos/sdd-tdd-y-trazabilidad]]
- [[fuentes/readme-agents-y-mejoras]]
