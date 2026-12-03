---
title: "AuditLog (Registro de auditoría)"
type: entidad
tags: [entidad, modelo, auditoria, trazabilidad]
source: ["backend/apps/persistence/models/audit_log.py", "docs/spec/00-glossary.md", "backend/apps/api/views/audit.py"]
---

# `AuditLog` (Registro de auditoría)

Registro de acciones relevantes del dominio: emisiones, verificaciones, revocaciones,
publicaciones de plantilla y cargas de Excel. Sirve para trazabilidad y para depurar
flujos. Ver [[conceptos/auditoria]].

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `entity_type` | texto ≤ 50 | Tipo de entidad afectada. |
| `entity_id` | UUID, nulo | Entidad afectada, si aplica. |
| `action` | texto ≤ 50 | Acción, por ejemplo `verify_by_dni`. |
| `metadata` | JSON | Detalles. Por defecto `{}`. |
| `actor` | texto ≤ 100 | Quién actuó. Vacío en accesos públicos. |
| `created_at` | fecha y hora, indexada | Automática. Orden: más reciente primero. |

## Consulta

`GET /audit-logs` con filtros (RF-17) y `GET /audit-logs/{id}`. Interfaz: `/admin/audit`.

**Pendiente**: el glosario la describe como inmutable, pero no hay trigger verificado para
esta tabla (sí lo hay para `EmailLog`). Ver [[sintesis/inconsistencias-detectadas]].

## Relacionado
- [[conceptos/auditoria]] · [[entidades/email-log]]
