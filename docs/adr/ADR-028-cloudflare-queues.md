# ADR-028 — Emisión en segundo plano con Cloudflare Queues

**Estado**: Aceptado
**Fecha**: 2026-12-14
**Decisores**: Producto
**Requisitos afectados**: RF-09 (RN-09.18..RN-09.21), RNF-14

## Contexto

El despliegue debe usar solo Cloudflare, que no ofrece Redis. Celery (ADR-026) necesita un broker.

## Decisión

- El puerto `issuance_queue` gana un segundo adaptador, elegido por `ISSUANCE_QUEUE`
  (`celery` por defecto, `cloudflare`). Celery se conserva para desarrollo y servidor propio.
- Django publica con la API HTTP de Queues. Un Worker consumidor llama al endpoint interno
  `POST /api/v1/internal/issuance-jobs`; la lógica queda en Django.
- El lote se emite por trozos: cada mensaje emite hasta `ISSUANCE_CHUNK_SIZE` filas y publica el
  siguiente, para no depender de una petición larga.

## Consecuencias

- Queues entrega al menos una vez: la idempotencia por fila (INV-06) y el bloqueo por promoción
  siguen siendo necesarios.
- El endpoint interno usa su propio secreto (`QUEUE_SECRET`): el frontend añade `X-Edge-Secret` a todo
  lo que reenvía, así que ese secreto no basta para distinguir al consumidor.
- El bloqueo por trozo dura poco (15 min): si el contenedor muere, el reintento puede continuar.

## Alternativas descartadas

- Consumo por *pull* HTTP desde un proceso propio: exige un proceso siempre encendido.
- Celery sobre Redis de terceros: incumple el requisito.
