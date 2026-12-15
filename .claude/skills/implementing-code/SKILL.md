---
name: implementing-code
description: Patrones de implementación limpia. Usalo al escribir código nuevo en backend (Django, Clean Architecture) o frontend (Next.js, TypeScript).
---

# Implementación limpia

Escribe código nuevo siguiendo las capas y convenciones de `AGENTS.md`. Antes de escribir, confirma la spec y la prueba roja (ver `test-driven-development`).

## Backend: dónde va cada cosa

| Qué | Dónde | Regla |
|---|---|---|
| Regla de negocio pura, validación | `apps/domain/` | Sin Django, DRF, Celery ni otras capas. |
| Caso de uso (orquesta) | `apps/application/<módulo>/service.py` | Usa puertos de repositorio, nunca modelos ORM. |
| Acceso a datos | `apps/persistence/repositories/` | Implementa el puerto de `domain/repositories/`. |
| Endpoint HTTP | `apps/api/views/` | Valida, llama al servicio, serializa. Nada de lógica de negocio. |
| Adaptador externo | `apps/infrastructure/` | Storage, email, crypto. |

- Errores de dominio: `raise DomainError(code="snake_case_code")` con mensaje en español.
- Errores de API: RFC 7807, sin stack traces.
- IDs nuevos: UUID v7 (ADR-018).
- Respuestas públicas: serializar campo por campo (lista blanca), nunca el modelo completo.

## Frontend: patrones del proyecto

- Llamadas a la API solo desde `lib/api/resources/*.ts`, usando los hooks de `lib/api/hooks/`.
- Tipos desde `lib/types.d.ts` (generados del contrato OpenAPI). No escribir tipos de API a mano.
- Validación de formularios en `lib/validation/`.
- Textos de UI en español, en `messages/es-PE.json` cuando se reutilizan.
- Componentes de `components/ui/` son base; los de dominio van en `components/admin/` o `components/public/`.
- Diálogos de acciones irreversibles usan confirmación (`components/forms/confirm-dialog.tsx`).

## Prohibido

- `print()` para depuración (usa `logging`).
- Secretos en el código.
- `except Exception:` sin log.
- Código sin prueba.
- Mockear la base de datos en pruebas de integración.

## Checklist antes de dar por terminado

- [ ] Spec existe o se actualizó.
- [ ] Prueba escrita, vista en rojo y ahora en verde.
- [ ] `make lint` / `make fe-lint` y `make lint-imports` limpios.
- [ ] Matriz de trazabilidad y backlog actualizados.
