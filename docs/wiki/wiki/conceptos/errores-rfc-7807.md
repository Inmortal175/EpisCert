---
title: "Errores de API en formato RFC 7807"
type: concepto
tags: [errores, api, rfc-7807, problem-json, dominio]
source: ["AGENTS.md", "docs/spec/schemas/problem.schema.json", "backend/apps/api/exception_handler.py", "backend/apps/domain/exceptions.py"]
---

# Errores de API en formato RFC 7807

Todo error de la API responde con `application/problem+json` (RFC 7807), según
AGENTS.md. El cuerpo se valida con `docs/spec/schemas/problem.schema.json`.

## Reglas

- **Errores de dominio**: se lanzan como `DomainError(code="...")`
  (`backend/apps/domain/exceptions.py`). Ejemplos: `font_not_allowed` (render) y
  `enrollment_not_ready` (ejemplo de AGENTS.md). El trigger de INV-01 lanza
  `immutable_after_publish` directamente desde la base de datos.
- **Traducción**: `backend/apps/api/exception_handler.py` convierte el `DomainError` en
  un problema con estado HTTP adecuado.
- **Nunca** se expone un stack trace al cliente.
- Los errores inesperados se registran con `logging` (sin `except Exception:` silencioso).

## Mensajes

Los mensajes de error son **español latinoamericano**; los códigos son **inglés**
(ADR-001). Ver [[conceptos/convenciones-de-idioma]].

## Relacionado
- [[conceptos/arquitectura-en-capas]] · [[sintesis/referencia-api]]
- [[fuentes/esquemas-json]]
