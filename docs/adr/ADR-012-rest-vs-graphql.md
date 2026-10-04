# ADR-012 — REST en lugar de GraphQL para fase 1

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend, Dev frontend
**Requisitos afectados**: RNF-01, RNF-02, RNF-13
**Controles ISO 27001**: A.8.20, A.8.28

---

## Contexto

Se evalúa adoptar GraphQL en lugar de REST para la API del sistema.
El objetivo declarado es "que el sistema sea rápido" y "prepararse para escalar".

El sistema tiene:
- 1 cliente principal (Next.js).
- 1 rol de usuario (Administrador).
- 2 endpoints públicos de verificación (DNI y QR).
- Fase 1: cliente-servidor simple.
- Fase 2: escalado horizontal con worker.

Ya se ha invertido esfuerzo en:
- `docs/api/openapi.yaml` (contrato completo).
- `docs/spec/schemas/*.json` (5 JSON Schemas compartidos front/back).
- `tests/api/test_openapi_contract.py` (validación con schemathesis).
- `docs/adr/ADR-001..011` (11 decisiones arquitectónicas).
- Tests rojos de invariantes y seguridad.

## Opciones consideradas

### Opción A — REST (DRF + drf-spectacular)
- **Pro**: Todo el andamiaje ya existe. Caching HTTP estándar. CDN-friendly para endpoints públicos. Depuración simple (curl, navegador). Tipos generados con `openapi-typescript`.
- **Pro**: Endpoint compuesto resuelve el único caso de "muchos datos anidados" (editor de plantillas).
- **Contra**: Múltiples requests por pantalla sin endpoint compuesto.

### Opción B — GraphQL (Strawberry o Graphene)
- **Pro**: 1 request por pantalla. Frontend evoluciona sin tocar backend.
- **Contra**: Rehacer todo el andamiaje (OpenAPI, schemas, tests, ADRs).
- **Contra**: Requiere DataLoader obligatorio para evitar N+1; sin él, es más lento que REST.
- **Contra**: Pierde caché HTTP/CDN en endpoints públicos (POST).
- **Contra**: Rate limiting por complejidad de query (más complejo).
- **Contra**: Auditoría por query es ambigua (una query puede tocar 5 recursos).

### Opción C — REST en fase 1, GraphQL en fase 2 (si aplica)
- **Pro**: Aprovecha lo hecho. No bloquea GraphQL futuro.
- **Pro**: Se puede montar GraphQL **en paralelo** a REST reutilizando el dominio.
- **Contra**: Ninguna relevante.

## Decisión

**Se adopta la Opción C: REST en fase 1.**

Razones concretas:
1. El andamiaje REST ya existe y es robusto.
2. GraphQL no aporta velocidad real sin DataLoader, y con DataLoader iguala a REST con endpoint compuesto.
3. Los endpoints públicos se benefician de caché HTTP/CDN, que GraphQL pierde.
4. El sistema es single-tenant, un rol, un cliente. GraphQL brilla con múltiples consumidores.
5. La performance real depende de: índices, prefetch, endpoint compuesto, CDN, caché Redis. Nada de eso requiere GraphQL.

## Consecuencias

### Positivas
- Se conserva el trabajo hecho.
- Caching HTTP out-of-the-box.
- Endpoints públicos cacheables en CDN → RNF-02 (<500ms p95) más fácil de cumplir.
- Auditoría simple (1 endpoint = 1 acción).
- Rate limiting simple (por endpoint).
- Depuración trivial.

### Negativas
- El editor de plantillas necesita un endpoint compuesto para evitar 3-4 requests.
- El frontend no tiene la flexibilidad de "pedir solo lo que necesita" en cada pantalla.
  - Mitigación: campo `fields=` en query param para selección de campos.

### Neutras
- Si en fase 2 aparecen múltiples consumidores heterogéneos (mobile + partners), se monta GraphQL en paralelo sin reescribir dominio.

## Implementación

### Endpoint compuesto para el editor

    GET /api/v1/template-versions/{id}/editor

Devuelve en una sola respuesta:
- Metadata de la versión.
- FieldPlacements con sus ParagraphFormat.
- ImagePlacements con sus Assets.
- FieldDefinitions disponibles para ese CertificateType.

Implementación con `select_related` + `prefetch_related` para evitar N+1.

### Selección de campos vía query param

    GET /api/v1/certificates?fields=id,issued_at,status

Permite al cliente pedir solo los campos que necesita, sin over-fetching.

### ETags para caching cliente

Cada respuesta de recurso individual incluye un ETag basado en
`id` + `updated_at`. El cliente reenvía `If-None-Match` y el servidor
responde 304 si no cambió.

## Métricas de éxito (a validar en fase 1)

| Escenario | Objetivo | Cómo se verifica |
|---|---|---|
| Editor de plantillas carga | 1 request, < 200ms p95 | Benchmark con `locust` |
| Verificación por QR (cache hit) | < 50ms p95 | Cloudflare analytics |
| Verificación por QR (cache miss) | < 500ms p95 | Benchmark |
| Listado de certificados (50) | < 300ms p95 | Benchmark |
| Emisión de 1000 certificados | < 10 min | Test de carga |

## Referencias

- `docs/spec/04-performance.md` — Guía de performance.
- `docs/api/openapi.yaml` — Contrato REST.
- `docs/diagrams/component.puml` — Componentes del backend.
- OWASP API Security Top 10.
- ISO 27001:2022 A.8.20, A.8.28.
