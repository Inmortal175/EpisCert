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

- [ ] Caché de PDFs emitidos (son inmutables): `Cache-Control: max-age=31536000, immutable`.
- [ ] Caché Redis de queries de verificación (TTL 60s).
- [ ] Celery para emisión de lotes > 100 filas.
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
- [ ] Cache de `/public/verify/*` con `Cache-Control: max-age=60`.
- [ ] Redis para sesiones + throttling.

### Fase 2

- [ ] CDN para PDFs estáticos.
- [ ] Read replica de Postgres si la lectura domina.

## Medición continua

- [ ] Sentry Performance para trazas.
- [ ] Benchmark mensual de los 5 escenarios clave (tabla en ADR-012).
- [ ] Alertas si p95 de verificación > 500ms.
