# ADR-004 — Token QR opaco con URL (no firmado, sin datos personales)

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: INV-07, RF-10, RF-12, RF-21, RNF-05, RNF-06, RNF-24
**Controles ISO 27001**: A.8.24 (criptografía), A.8.11, A.8.12 (fuga/enumeración)

---

## Contexto

Cada `Certificate` lleva un QR que permite verificarlo escaneándolo. El QR
codifica una URL `/verify/{token}`. Hay que decidir **qué es** ese token,
porque de ello dependen:

- La privacidad: el QR es público y cualquiera puede leerlo.
- La seguridad: un token adivinable permitiría enumerar certificados.
- La operación: expiración, revocación, conteo de escaneos y auditoría.

El glosario (`docs/spec/00-glossary.md`) define **VerificationToken** como
"token opaco asociado 1:1 a un Certificate... No contiene información del
titular". INV-07 exige ≥32 bytes de entropía, unicidad y opacidad. ADR-011
exige respuesta uniforme y anti-enumeración en los endpoints públicos.

## Opciones consideradas

### Opción A — Token firmado (JWT) con `certificate_id` y datos del titular
- **Pro**: Verificación sin consultar la BD; el token es autocontenido.
- **Contra**: El QR contendría información (o referencias decodificables)
  del titular → viola la privacidad y RN-10.4.
- **Contra**: Revocar/expirar exige blacklist o rotación de clave; una vez
  emitido, el JWT es válido hasta expirar aunque el certificado se revoque.
- **Veredicto**: ❌ Rechazada.

### Opción B — Token opaco aleatorio, almacenado en la BD
- **Pro**: No contiene DNI, ni `certificate_id`, ni nada decodificable.
- **Pro**: Permite expiración, revocación y `scan_count` a nivel de fila.
- **Pro**: La verificación es una búsqueda por índice (barata, cacheable).
- **Contra**: Requiere una consulta a la BD por escaneo.
- **Veredicto**: ✅ Aceptada.

### Opción C — Token derivado determinista (HMAC de `certificate_id` + secreto)
- **Pro**: No requiere almacenar el token; se recalcula.
- **Contra**: El token cambia si rota el secreto → rompe QR ya impresos.
- **Contra**: Depende de una clave; un compromiso permite forjar tokens.
- **Veredicto**: ❌ Rechazada.

## Decisión

**Se adopta la Opción B.**

- El token se genera con `secrets.token_urlsafe(32)` (CSPRNG, ≥256 bits),
  lo que produce ≥43 caracteres (INV-07).
- Se almacena en `VerificationToken.token` con restricción `UNIQUE`, y la
  fila es 1:1 con `Certificate` (`certificate_id` `UNIQUE`).
- El QR codifica la URL completa: `{PUBLIC_BASE_URL}/verify/{token}`. La
  URL **no** incluye DNI, `certificate_id` ni datos del titular.
- El token **no es un JWT** y **no está firmado**. La política JWT
  (ADR-010) aplica solo a la autenticación del Administrador.
- `expires_at` es opcional; si expiró, la verificación responde 410
  (RF-12, RN-12.1). El token **no** se invalida al revocar el certificado:
  debe seguir resolviendo e indicar "revocado" (RF-13, RN-13.2).
- Cada escaneo incrementa `scan_count` y registra `AuditLog` (RF-14).

## Consecuencias

### Positivas
- Cero datos personales en el QR (RNF-06, INV-07, RN-10.2/RN-10.4).
- No enumerable: 256 bits hacen inviable adivinar tokens (RF-21, RNF-24).
- Expiración, revocación y auditoría por fila, sin blacklist externa.
- Independiente de la rotación de claves JWT del panel (ADR-010).
- Aporta al render determinista: el token queda congelado en el momento de
  la emisión.

### Negativas
- Cada escaneo requiere una consulta a la BD (mitigable con índice en
  `token` y caché Redis con TTL corto, ver `04-performance.md`).
- La URL del QR es más larga que un token crudo (aceptable).

### Neutras
- `PUBLIC_BASE_URL` es configuración por entorno; cambiarlo no invalida
  tokens (la verificación se hace por `token`, no por URL).

## Implementación

- Generación en `apps/domain/qr/` (puro): `secrets.token_urlsafe(32)`.
- Persistencia en `VerificationToken` (`apps/persistence/models/`) con
  `UNIQUE(token)` e índice; `certificate_id` `UNIQUE` (1:1).
- Construcción de la URL del QR en la emisión
  (`docs/diagrams/seq-issuance.puml`): `{base}/verify/{token}`.
- Endpoint `GET /api/v1/public/verify/{token}` (`docs/api/openapi.yaml`,
  `minLength: 40`, `maxLength: 64`): 404 uniforme si no existe, 410 si
  expiró, 200 con estado `issued|revoked`.
- Rate limiting por IP (ADR-011) y auditoría de cada escaneo.
- El token nunca se expone en listados de administración salvo el necesario
  para construir el QR.

## Referencias

- `docs/spec/01-invariants.md` — INV-07 (token opaco y único).
- `docs/spec/02-use-cases.md` — US-04 (emisión), US-06 (verificación por QR).
- `docs/spec/03-requirements.md` — RF-10, RF-12, RF-21, RNF-05, RNF-06, RNF-24.
- `docs/spec/04-performance.md` — índice en `verification_token.token`, caché Redis.
- `docs/api/openapi.yaml` — `/public/verify/{token}`.
- `docs/diagrams/er-v3.puml` — `VERIFICATION_TOKEN` (`token UNIQUE`, `scan_count`).
- `docs/diagrams/class-v3.puml` — `VerificationToken.register_scan()`, `is_valid()`.
- `docs/diagrams/seq-issuance.puml` — generación del token e inyección del QR.
- `docs/diagrams/seq-verify-qr.puml` — resolución del token y estados 404/410.
- ADR-010 — la política JWT es solo para el panel admin, no para el QR.
- ADR-011 — anti-enumeración, respuesta uniforme y rate limiting.
