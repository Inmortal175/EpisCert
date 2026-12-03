---
title: "Auditoría (AuditLog)"
type: concepto
tags: [auditoria, trazabilidad, log, legal, rnf]
source: ["docs/spec/00-glossary.md", "docs/spec/02-use-cases.md", "backend/apps/persistence/models/audit_log.py", "backend/apps/application/verification/service.py", "backend/apps/api/views/audit.py"]
---

# Auditoría (AuditLog)

`AuditLog` guarda las acciones relevantes del sistema para trazabilidad legal y para
depurar flujos (RF-14, RNF-09). **No es** el log de la aplicación: eso es infraestructura.

## Campos

| Campo | Contenido |
|---|---|
| `entity_type` | Tipo de entidad afectada (texto corto). |
| `entity_id` | UUID de la entidad, opcional. |
| `action` | Acción (texto corto). |
| `metadata` | JSON con detalles. Por defecto `{}`. |
| `actor` | Quién lo hizo. Vacío si es anónimo. |
| `created_at` | Fecha y hora, indexada. |

Orden por defecto: más reciente primero.

## Acciones que se registran

Las acciones citadas en la spec y en los ADR incluyen:

- `verify_by_dni` y las verificaciones por token. Toda consulta pública se audita, sea válida o no (RNF-25).
- `refresh_reuse_detected` (ADR-010).
- Emisión, revocación, publicación de plantilla y carga de Excel (glosario).

## Consulta

- `GET /audit-logs` con filtros (RF-17) y `GET /audit-logs/{id}`.
- Interfaz: `/admin/audit` (US-08).

## Inmutabilidad

El glosario la define como registro inmutable. La spec **no** declara un invariante
numerado para `AuditLog`. La inmutabilidad con trigger está verificada solo para
`EmailLog` (INV-10) y para placements publicados (INV-01). Para `AuditLog` no se verificó
un trigger en esta pasada. Ver [[sintesis/inconsistencias-detectadas]].

## Relacionado
- [[entidades/audit-log]] · [[conceptos/anti-enumeracion-y-rate-limit]] · [[conceptos/revocacion]]
- [[fuentes/casos-de-uso]] (US-08)
