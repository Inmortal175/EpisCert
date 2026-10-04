# ADR-011 — Defensa en profundidad para endpoints públicos

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: RF-20, RF-21, RNF-06, RNF-08, RNF-24, RNF-25, RNF-26
**Controles ISO 27001**: A.5.7, A.8.11, A.8.12, A.8.16, A.8.20

---

## Contexto

Los endpoints públicos (`/public/verify?dni=` y `/public/verify/{token}`) no requieren autenticación. Eso los expone a:
- Enumeración masiva de DNIs.
- Scraping de certificados.
- DDoS.
- Fuerza bruta sobre tokens (improbable dado 256 bits, pero posible).
- Fuga de datos por respuestas demasiado ricas.

"Público" no significa "sin protección". Necesitamos una política de defensa en profundidad.

## Decisión

Se aplica un conjunto de **capas de defensa**, cada una independiente:

### Capa 1 — Rate limiting
- Por IP: 60 req/min (default).
- Por DNI (en `/public/verify`): 10 req/min por DNI.
- Backoff exponencial tras N intentos.
- Headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `Retry-After`.

### Capa 2 — Anti-enumeración
- Respuesta **uniforme**: DNI existente sin certificados = DNI inexistente.
- Status idéntico (200 OK con lista vacía).
- Tiempo de respuesta constante (desviación < 50 ms).
- IDs son UUID v4 (no secuenciales).
- Tokens QR ≥ 256 bits.

### Capa 3 — Lista blanca de campos
- La respuesta se construye explícitamente campo por campo.
- Nunca se serializa el modelo completo.
- Campos permitidos: `certificate_type_name`, `issued_at`, `status`, `token`.
- Prohibidos: `dni`, `full_name`, `email`, `row_data`, `data_snapshot`.

### Capa 4 — Auditoría
- Cada request público queda en `AuditLog` con IP, timestamp, endpoint, resultado.
- Retención ≥ 5 años.

### Capa 5 — CORS
- `Access-Control-Allow-Origin` solo desde el dominio oficial.
- `Access-Control-Allow-Credentials: false` (endpoints públicos no usan cookies).

### Capa 6 — Headers de seguridad
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Content-Security-Policy` estricta
- `Referrer-Policy: no-referrer`
- `Strict-Transport-Security` (HSTS)

### Capa 7 — Alertas
- Alerta si requests públicos/hora > 5× promedio 24h.
- Alerta si ratio de 404/410 sobre tokens > 20% (posible fuerza bruta).

### Capa 8 — Idempotencia
- Endpoints públicos solo aceptan GET.
- No mutan estado salvo `scan_count` (que es audit, no negocio).

## Consecuencias

### Positivas
- Enumeración masiva se vuelve costosa e inútil.
- Fuga de datos por respuestas ricas se elimina por diseño.
- Ataques detectables y auditables.
- Cumple RNF-06, RNF-08, RNF-24, RNF-25, RNF-26.

### Negativas
- Latencia adicional por el rate limiter (Redis).
- Complejidad de configuración (Redis + throttling DRF).
- Falsos positivos en rate limit si hay NAT compartido (ej. universidad).

### Neutras
- Requiere monitoreo continuo.

## Implementación

```python
# config/settings/base.py
REST_FRAMEWORK = {
    "DEFAULT_THROTTLE_CLASSES": [
        "apps.api.throttling.PublicIPThrottle",
        "apps.api.throttling.PublicDniThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "public_ip": "60/min",
        "public_dni": "10/min",
    },
}
```

```python
# apps/api/throttling.py
class PublicIPThrottle(SimpleRateThrottle):
    scope = "public_ip"

    def get_cache_key(self, request, view):
        return f"throttle:public_ip:{self.get_ident(request)}"


class PublicDniThrottle(SimpleRateThrottle):
    scope = "public_dni"

    def get_cache_key(self, request, view):
        dni = request.query_params.get("dni")
        if not dni:
            return None
        return f"throttle:public_dni:{dni}"
```

## Referencias
- OWASP API Security Top 10 (API4:2023 — Unrestricted Resource Consumption)
- OWASP ASVS v4.0 (V11: Business Logic, V13: API)
- ISO 27001:2022 A.5.7, A.8.11, A.8.12, A.8.16, A.8.20