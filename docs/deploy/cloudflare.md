# Despliegue con Cloudflare

Estado: **preparado y verificado en compilación, no desplegado.** No se ejecutó `wrangler deploy` (requiere
tu cuenta de Cloudflare) ni se probó el Worker contra un backend real. Lo verificado y lo pendiente están al final.

## Qué va dónde

Django, Celery, pyHanko, ReportLab y PostgreSQL **no pueden correr en Cloudflare Workers** (Workers ejecuta
JavaScript/WASM; Python allí es beta, sobre Pyodide, sin soporte de Django ni de las librerías con extensiones
nativas que usa la firma). Por eso la arquitectura es mixta:

```
Navegador ──► Worker de Cloudflare (Next.js con OpenNext)
                 │  reescribe /api/v1/* (mismo origen: cookies httpOnly SameSite=Strict, sin CORS)
                 ▼
              Cloudflare Containers (Django + gunicorn)  ──►  PlanetScale Postgres (datos y caché)
                 │            └──► Cloudflare Queues ──► Worker consumidor ──► Django
                 └──────────────► Cloudflare R2 (PDFs, plantillas, logos)
```

| Pieza | Dónde | Estado |
|---|---|---|
| Frontend (Next.js 15) | Cloudflare Workers, con `@opennextjs/cloudflare` | Compila; Worker de 7,4 MB (1,5 MB comprimido) |
| Backend | Cloudflare Containers (plan Workers Paid) | Imagen de producción existente; falta la sonda (`deploy/cloudflare-spike/`) |
| PostgreSQL | PlanetScale, creado y facturado desde Cloudflare | Configuración lista (T-289), sin probar contra el servicio |
| Caché y límites de tasa | La misma base (`DatabaseCache`) | Listo (T-289) |
| Cola de emisión | Cloudflare Queues + Worker consumidor | Listo (T-290), sin probar contra Cloudflare |
| Archivos | Cloudflare R2 (API S3) | Adaptador `S3Storage` implementado y probado |

El requisito es usar **solo Cloudflare** (una cuenta y una factura). PostgreSQL lo opera PlanetScale.

### Alternativas descartadas

| Alternativa | Por qué no |
|---|---|
| D1 | Es SQLite: el adaptador de Django para D1 no soporta transacciones, no se alcanza directo desde un contenedor y obligaría a rehacer triggers y bloqueos |
| Hyperdrive para Django | Es un binding de Workers; la documentación no describe cómo usarlo con psycopg desde un contenedor. El pooling lo da el PgBouncer de PlanetScale |
| Neon y Upstash | Proveedores fuera de Cloudflare |

## Base de datos: PlanetScale Postgres

1. En el panel: Storage & databases → Postgres & MySQL (Hyperdrive) → crear base PlanetScale. Ofrece PostgreSQL 17 y 18.
2. Toma host, usuario (`rol.id_de_rama`) y contraseña del panel de PlanetScale.
3. Variables del backend:
   ```
   POSTGRES_HOST=<host>
   POSTGRES_PORT=6432                # PgBouncer, modo transacción
   POSTGRES_DB=<base>
   POSTGRES_USER=<rol.id_de_rama>
   POSTGRES_PASSWORD=<contraseña>
   DB_POOLED=true
   POSTGRES_SSLMODE=verify-full
   POSTGRES_SSLROOTCERT=/etc/ssl/certs/ca-certificates.crt
   CACHE_BACKEND=database
   ```
4. Las migraciones van por la conexión **directa** (`POSTGRES_PORT=5432`, `DB_POOLED=false`):
   `python manage.py migrate` y `python manage.py createcachetable`.

**Sin verificar:** la conexión real (TLS y nombre de usuario), la suite sobre PostgreSQL 17 o 18 (desarrollo usa 16)
y si la base creada desde Cloudflare admite conexiones desde un contenedor; la documentación solo menciona Workers.
Un solo nodo **no es alta disponibilidad**. Con la caché en la base, cada consulta pública también escribe en ella:
mídelo con la prueba de carga.

## 1. Archivos en R2

1. Crea un bucket en R2 y un token de API de R2 con permiso de lectura y escritura sobre ese bucket.
2. En el backend (`.env.prod`):
   ```
   STORAGE_BACKEND=s3
   S3_BUCKET=<bucket>
   S3_ENDPOINT_URL=https://<id-de-cuenta>.r2.cloudflarestorage.com
   S3_ACCESS_KEY_ID=...
   S3_SECRET_ACCESS_KEY=...
   S3_REGION=auto
   ```
   Si falta algo, el backend **no arranca** y dice qué falta.
3. Las URI nuevas son `s3://<bucket>/<clave>`. Los archivos que ya existan en disco (`file://...`) **no se
   migran solos**: una instalación nueva no tiene el problema; una existente necesita copiar `media/` al bucket y
   reescribir las URI. Esa migración no está hecha.

## 2. Backend

Variables nuevas o que cambian respecto a `deploy/produccion.md`:

| Variable | Valor |
|---|---|
| `ALLOWED_HOSTS` | El host público del backend (el que usa el Worker), no solo el dominio de la app |
| `CSRF_TRUSTED_ORIGINS`, `CORS_ALLOWED_ORIGINS` | El dominio público del Worker, con `https://` |
| `PUBLIC_BASE_URL` | URL pública del frontend (va en el QR y en los correos) |
| `EDGE_SECRET` | Secreto compartido con el Worker (≥ 32 caracteres); ver «IP del cliente y aislamiento» |
| `NUM_PROXIES` | Solo sin Worker (nginx): saltos de confianza entre el cliente y Django |
| `SIGNING_TRUST_ROOTS_DIR`, `SIGNING_CRL_DIR` | Directorios con las raíces de INDECOPI/RENIEC y las CRL |
| `SIGNING_FETCH_REVOCATION` | `true` si el servidor puede salir a RENIEC |

**Raíces de confianza.** El repositorio no incluye las raíces reales. Antes de importar la primera firma, coloca
en `SIGNING_TRUST_ROOTS_DIR` los certificados raíz y subordinados de RENIEC/INDECOPI (`.pem`, `.crt`, `.cer` o
`.der`). Sin ellos, la importación responde 503 `trust_list_unavailable`. Se releen en cada validación: no hace
falta reiniciar. Para usar la TSL oficial (T-282) define `SIGNING_TSL_URL` y `SIGNING_TSL_SIGNER_CERT` (certificado con el que se firma la lista, entregado por un canal confiable) y programa `python manage.py refresh_trust` (diario). Con la TSL activa manda sobre el directorio; si está vencida o no verifica, la importación responde 503 `trust_list_unavailable`.

En Cloudflare no hay worker de Celery ni Redis: la emisión va por Queues (ver «Cola de emisión»).

### Usar la base solo cuando haga falta

PlanetScale prorratea el cobro, así que la base se crea para las pruebas o la presentación y se borra después.
**Borrarla elimina los datos**, y mientras no exista, el QR de los certificados emitidos no se puede verificar:
no sirve para certificados reales entregados a personas.

Antes de borrar, respalda por la conexión directa (puerto 5432), con la misma versión mayor de PostgreSQL:

```
docker run --rm -e PGPASSWORD -v "${PWD}:/backup" postgres:18 pg_dump -Fc -f /backup/cert.dump \
  "host=<host> port=5432 user=<rol.id_de_rama> dbname=<base> sslmode=verify-full sslrootcert=system"
```

Para recuperarla, crea otra base, restaura con `pg_restore --no-owner -d "<cadena de conexión>" /backup/cert.dump`
y actualiza las variables `POSTGRES_*`. Sin respaldo, ejecuta `migrate`, `createcachetable` y crea el administrador.
Conserva también `DJANGO_FERNET_KEY`: sin ella no se descifra la contraseña SMTP guardada.
No se probó contra PlanetScale.

## Cola de emisión: Cloudflare Queues (ADR-028)

1. Crea las colas: `npx wrangler queues create cert-issuance` y `npx wrangler queues create cert-issuance-dlq`.
2. Crea un token de API con el permiso «Queues Edit».
3. Variables del backend:
   ```
   ISSUANCE_QUEUE=cloudflare
   CF_ACCOUNT_ID=<id de cuenta>
   CF_QUEUE_ID=<id de la cola cert-issuance>
   CF_QUEUES_API_TOKEN=<token>
   QUEUE_SECRET=<secreto de 32+ caracteres>
   ISSUANCE_ASYNC_THRESHOLD=25       # lo mayor se emite por la cola
   ISSUANCE_CHUNK_SIZE=25            # filas por mensaje
   GUNICORN_CMD_ARGS=--timeout 120   # el valor por defecto (30 s) puede cortar un trozo
   ```
4. Consumidor (desde `frontend/`): define los secretos `BACKEND_URL`, `QUEUE_SECRET` y `EDGE_SECRET` con
   `npx wrangler secret put <NOMBRE> -c workers/wrangler.issuance-consumer.jsonc` y despliega con
   `npx wrangler deploy -c workers/wrangler.issuance-consumer.jsonc`.

Un mensaje que falla 30 veces pasa a `cert-issuance-dlq`; la promoción queda en `issuing` y el botón «Reanudar»
publica otro. **Sin probar:** la publicación y el consumo reales, y cuánto tarda un trozo con R2.

## 3. Frontend en Workers

`BACKEND_URL` y `APP_BASE_PATH` se leen **al compilar** (reescritura de `/api/v1`). Además `BACKEND_URL` y `EDGE_SECRET` se definen como secretos del Worker, que el middleware lee en ejecución.

```
# En una carpeta limpia del repositorio, dentro de Docker (AGENTS.md):
docker compose -f docker-compose.dev.yml run --rm -e BACKEND_URL=https://api.tu-dominio.pe \
  -e APP_BASE_PATH= frontend npm run cf:build
```

Para desplegar necesitas tu cuenta (esto no lo hice yo):

```
npx wrangler login
npm run cf:deploy          # compila y sube; usa frontend/wrangler.jsonc
```

Luego asigna el dominio en el panel de Cloudflare (Workers → tu Worker → Domains & Routes). Si usas un
`APP_BASE_PATH` como `/cert`, el Worker debe atender esa ruta del dominio.

`npm run cf:preview` levanta el Worker localmente para probarlo antes de subirlo.

## IP del cliente y aislamiento del backend (RNF-30)

Resuelto con un secreto compartido entre el Worker y el backend (`EDGE_SECRET`):

- El middleware del frontend (`frontend/middleware.ts`) reenvía `/api/v1/*` al `BACKEND_URL` **añadiendo**
  `X-Edge-Secret` y `X-Client-IP` (tomada de `CF-Connecting-IP`, que Cloudflare fija y el navegador no puede
  falsear). Descarta cualquier `X-Edge-Secret`, `X-Client-IP` o `X-Forwarded-For` que traiga el navegador.
- El backend, con `EDGE_SECRET` definido, responde 403 `edge_forbidden` a todo lo que no traiga el secreto
  (excepto `GET /api/v1/health`, la sonda de vida) y toma la IP de `X-Client-IP` solo si el secreto coincide.
  `django-axes` y los límites de la verificación pública usan esa misma IP.
- Sin `EDGE_SECRET` (despliegue con nginx) nada cambia: sigue valiendo `NUM_PROXIES`.

Configuración (el mismo valor, de al menos 32 caracteres, en ambos lados):

```
python -c "import secrets; print(secrets.token_urlsafe(48))"   # ejecútalo en un contenedor
# Backend: EDGE_SECRET=<valor> en el .env del backend y del worker de Celery
npx wrangler secret put EDGE_SECRET     # Worker
npx wrangler secret put BACKEND_URL     # Worker (el middleware lo lee en ejecución)
```

Aun con el secreto, limita la entrada del backend a Cloudflare si tu proveedor lo permite (defensa en capas).
Rota el secreto cambiándolo en ambos lados; entre un cambio y otro habrá 403 breves.

## Riesgos y pendientes

1. **Datos existentes en disco** (ver paso 1.3) y la **migración de la base** (`pg_dump` / `pg_restore`).
2. **Sin prueba real de extremo a extremo** contra Workers: compilé, medí el paquete y probé el reenvío de
   cabeceras del middleware contra un backend simulado. Haz `cf:preview` y recorre el flujo (login, plantilla,
   emisión, verificación pública) antes de apuntar el dominio. Comprueba además que, tras el Worker, el límite de
   intentos fallidos cuenta por usuario real y no por Cloudflare.
3. `compatibility_date` en `frontend/wrangler.jsonc` es 2025-06-01; wrangler sugiere actualizarla.
4. Sin DNIe real ni OCSP/CRL real de RENIEC probados (todo con certificados sintéticos).

## Pruebas de carga (k6)

`load/verify.js` ejercita `/api/v1/health` y la verificación pública (por DNI y, si pasas `TOKEN`, por token).
Corre en Docker con la imagen oficial de k6:

```
make load-test BASE_URL=https://staging.tu-dominio.pe/cert PROFILE=smoke
make load-test BASE_URL=... PROFILE=load  DNIS=12345678,87654321 TOKEN=<token real>
make load-test BASE_URL=... PROFILE=peak  LOAD_TEST_KEY=<clave>     # hasta 1000 usuarios virtuales
```

Umbrales (la prueba falla si no se cumplen): errores < 1 %, p95 < 1,5 s (health < 0,5 s). Un 429 del límite por
IP no cuenta como fallo.

Antes de `peak`:
1. Hazlo contra **staging**, no producción (otro Worker y otro backend con datos de prueba).
2. Cloudflare puede bloquear un pico desde pocas IP. Crea una regla de WAF que deje pasar la cabecera
   `X-Load-Test: <clave>`, o usa k6 Cloud (varias IP).
3. El límite por IP de la verificación pública dará 429 si todo sale de una IP: súbelo en staging.
4. Vigila CPU y conexiones de Postgres del backend mientras corre. Con eso dimensionas workers de gunicorn y el
   pool de la base.

Medido solo en local (`smoke`, 5 usuarios): 0 % de fallos, p95 150 ms. **No hay medición de 1000 usuarios**:
ese dato sale de correr `peak` en staging.

## Lista de salida (en orden)

1. Backend en contenedor con `DJANGO_SETTINGS_MODULE=config.settings.prod`; variables de `.env.prod.example`
   (incluidas `S3_*`, `EDGE_SECRET`, `SIGNING_*` y las de la base). Incluye las de «Cola de emisión»; no hacen
   falta Redis ni el worker de Celery.
2. `python manage.py migrate`, `python manage.py createcachetable` y crear el administrador.
3. Bucket R2 creado y variables `S3_*` verificadas (el backend no arranca si faltan).
4. Raíces de confianza RENIEC/INDECOPI en `SIGNING_TRUST_ROOTS_DIR`.
5. Sonda de vida de la plataforma: `GET /api/v1/health`.
6. Frontend: `cf:build` con `BACKEND_URL` y `APP_BASE_PATH`; `wrangler secret put EDGE_SECRET` y `BACKEND_URL`;
   `npm run cf:deploy`.
7. Dominio asignado al Worker; `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `CORS_ALLOWED_ORIGINS` y
   `PUBLIC_BASE_URL` con ese dominio.
8. `cf:preview` o staging: login, plantilla, emisión, verificación pública y descarga.
9. `make load-test PROFILE=load` y luego `peak` en staging; ajustar y repetir.
