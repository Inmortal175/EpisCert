---
title: "Rendimiento (metas medibles)"
type: fuente
tags: [rendimiento, performance, metas]
source: ["docs/spec/04-performance.md"]
---

# Rendimiento

Fuente: `docs/spec/04-performance.md` (51 líneas). Define las metas de rendimiento
que respaldan RNF-01 (emisión), RNF-02 (verificación), RNF-15 (worker) y RNF-18
(arranque).

## Qué cubre

- **Emisión**: tiempo para emitir un lote de certificados sobre la capa sincrónica
  de la fase 1 (ADR-008). Ver [[conceptos/emision-por-lote]].
- **Verificación pública**: latencia de búsqueda por DNI y por token, con el rate
  limit activo. Ver [[conceptos/verificacion-publica]].
- **Escalabilidad**: el worker Celery es opcional en la fase 1 y se escala aparte.
  Ver [[sintesis/configuracion-y-operacion]].

## Decisiones que influyen

- PostgreSQL con JSONB para los datos semiestructurados (ADR-023). Ver [[fuentes/adr-indice]].
- Índices en `audit_log.created_at`, `enrollment_batch.file_sha256` y `verification_token.token`
  (ver [[entidades/audit-log]], [[entidades/enrollment-batch]] y [[entidades/verification-token]]).

## Relacionado
- [[fuentes/requisitos-no-funcionales]]
