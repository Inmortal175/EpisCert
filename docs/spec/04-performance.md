# Guía de Performance

Checklist accionable para cumplir RNF-01, RNF-02, RNF-03.

## Backend (Django + DRF)

### Obligatorio desde fase 1

- [ ] Todos los FKs tienen índice (Django lo crea por defecto).
- [ ] Índices explícitos en: `person.dni`, `verification_token.token`, `person_enrollment(person_id)`, `certificate(person_enrollment_id)`, `audit_log(created_at)`.
- [ ] Todos los querysets usan `select_related` o `prefetch_related` cuando acceden a FKs.
- [ ] `django-debug-toolbar` en desarrollo con detección de N+1.
- [ ] Paginación obligatoria en todos los listados.
- [ ] Endpoint compuesto `/template-versions/{id}/editor`.
- [ ] ETags en todos los GETs de recursos individuales.

### Fase 2 (cuando haga falta)

- [ ] Descargas con `ETag: "{pdf_sha256}"` + `Cache-Control: private, no-cache` y `304` (RN-15.6, ADR-026). No `immutable`: el re-render (RN-09.10) cambia el PDF.
- [ ] Caché Redis de verificación, invalidado por generación tras cambios del admin; TTL 24 h como red de seguridad (RN-11.11..RN-11.14, RN-12.7, ADR-026).
- [ ] Celery para emisión de lotes > `ISSUANCE_ASYNC_THRESHOLD` (100) filas (RN-09.12..RN-09.17, ADR-026).
- [ ] PgBouncer si las conexiones superan 100.

## Frontend (Next.js)

### Obligatorio

- [ ] Server Components por defecto.
- [ ] `fetch` con `next: { revalidate: N }` donde aplique.
- [ ] `<Link prefetch>` en navegación principal.
- [ ] `next/image` para assets.
- [ ] Suspense + streaming para listados grandes.

## Infra

### Fase 1

- [ ] Cloudflare delante del proxy.
- [x] ~~Cache de `/public/verify/*` con `Cache-Control: max-age=60`~~ — descartado: un caché HTTP compartido salta la auditoría (RNF-25) y `scan_count` (ADR-026).
- [ ] Redis para sesiones + throttling.

### Fase 2

- [ ] CDN o `X-Accel-Redirect` para PDFs, solo si una medición lo justifica (ADR-026).
- [ ] Read replica de Postgres si la lectura domina.

## Medición continua

- [ ] Sentry Performance para trazas.
- [ ] Benchmark mensual de los 5 escenarios clave (tabla en ADR-012).
- [ ] Alertas si p95 de verificación > 500ms.
