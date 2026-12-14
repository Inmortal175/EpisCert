# Despliegue en producción

Todo el sistema corre en contenedores Docker en el servidor Ubuntu. Nada se
ejecuta en el host salvo Docker y Git. El dominio público es
`simalab.unsch.edu.pe` y la app vive en el path `/cert`.

## Arquitectura

```
Internet → edge (nginx existente, puertos 80/443)
              │  location /cert/  (red Docker EDGE_NETWORK)
              ▼
           cert_nginx (nginx, puerto interno 8080)      ← deploy/nginx/templates
              │  red interna "internal"
              ▼
           cert_frontend (Next.js standalone, basePath=/cert)
              │  rewrite /cert/api/v1/* → backend
              ▼
           cert_backend (Django + gunicorn) → cert_postgres, cert_redis
```

- Solo `cert_nginx` está en la red `EDGE_NETWORK`. Postgres, Redis, backend y
  frontend no publican puertos al host.
- Cabeceras: el edge añade `X-Forwarded-For` y `X-Forwarded-Proto`; `cert_nginx`
  añade su propia entrada a `X-Forwarded-For`. Django cuenta `NUM_PROXIES`
  saltos de confianza (2) para obtener la IP real del cliente. Con `NUM_PROXIES=0`
  Django ignora `X-Forwarded-For`, así que no se puede falsificar la IP.

## Primera vez

1. Clonar el repo en el servidor y crear el archivo de variables:
   ```
   cp .env.prod.example .env.prod
   ```
   Reemplazar cada `CAMBIAR` (secretos, credenciales de Postgres, SMTP,
   `WEB_CONCURRENCY`). Los secretos se generan con los comandos del propio archivo.
2. Desplegar (crea la red, construye imágenes, migra y arranca):
   ```
   make prod-deploy
   ```
3. Conectar el edge a la red de la app. Con el nombre del contenedor del nginx
   actual (ej. `nginx_edge`):
   ```
   docker network connect cert_edge nginx_edge
   ```
   Para que sobreviva a reinicios, declarar la red `cert_edge` como `external`
   en el compose del edge y añadirla a su servicio.
4. Añadir a la configuración del edge el bloque de
   `deploy/edge/cert.location.conf.example` dentro del `server` del dominio, y
   recargar el nginx del edge:
   ```
   docker exec nginx_edge nginx -t && docker exec nginx_edge nginx -s reload
   ```

## Emisión en segundo plano y caché (ADR-026)

- El contenedor `cert_worker` es **obligatorio**: `make prod-deploy` y `make prod-up` lo arrancan. Sin él, un lote con más de `ISSUANCE_ASYNC_THRESHOLD` filas queda en estado `issuing`; la pantalla de emisión avisa "La emisión parece detenida" tras 2 minutos sin avance y ofrece **Reanudar** (no duplica certificados).
- Verificar el worker: `docker logs cert_worker --tail 50` debe mostrar `celery@... ready`.
- Redis tiene `maxmemory` (`REDIS_MAXMEMORY`) con política `volatile-lru`: solo se expulsan claves con TTL (caché), nunca la cola.
- El caché de verificación se renueva solo cuando el administrador emite, revoca, re-renderiza o edita datos; los TTL son una red de seguridad.
- Si se cambia `ISSUANCE_TASK_MAX_SECONDS`, reiniciar `backend` y `worker`.

## Operación

| Acción | Comando |
|---|---|
| Ver estado | `make prod-ps` |
| Logs | `make prod-logs` |
| Actualizar a una nueva versión | `git pull && make prod-deploy` |
| Solo migrar | `make prod-migrate` |
| Bajar el stack (conserva datos) | `make prod-down` |

Cambiar `APP_BASE_PATH` exige reconstruir las imágenes (`make prod-build`):
el base path se incrusta en el build del frontend.

## Verificación

- `https://simalab.unsch.edu.pe/cert/` responde la página de verificación.
- `https://simalab.unsch.edu.pe/cert/api/v1/public/theme-settings` responde JSON.
- En `make prod-logs` la IP registrada por el backend es la del cliente, no la
  del edge ni la de `cert_nginx`.

## Cloudflare

Ver [cloudflare.md](cloudflare.md) para el despliegue con Cloudflare Workers (frontend) y R2 (archivos).

## Pendiente de confirmar

- **TLS**: `AUTH_COOKIE_SECURE`, HSTS y la redirección a HTTPS asumen HTTPS en
  el edge. Si el edge solo sirve HTTP, el login no funcionará (las cookies
  `Secure` no se envían por HTTP). Hay que habilitar TLS en el edge antes de
  exponer la app.

## Instalación manual con imágenes precompiladas (T-264)

Alternativa sin Git en el servidor. El paquete contiene `cert_images.tar`,
`docker-compose.prod.yml`, `.env.prod.example` y `deploy/`.

### Preparar el paquete (en la máquina de desarrollo)

```
docker compose --env-file .env.prod.example -f docker-compose.prod.yml build backend frontend
docker save -o <paquete>/cert_images.tar cert_backend:prod cert_frontend:prod postgres:16-alpine redis:7.4-alpine nginx:1.27-alpine
```

### Instalar (en el servidor, dentro de la carpeta del paquete)

| Comando | Qué hace |
|---|---|
| `bash deploy/instalar.sh env` | Genera `.env.prod` (permisos 600) con secretos nuevos. No sobrescribe uno existente. |
| `bash deploy/instalar.sh up` | Carga las imágenes, crea la red, migra y arranca sin compilar. |
| `bash deploy/instalar.sh admin` | Crea el usuario administrador. |
| `bash deploy/instalar.sh edge` | Conecta el nginx público a la red y le añade `location` para `/cert`. Si `nginx -t` falla, restaura el original. |
| `bash deploy/instalar.sh status` | Estado y logs del worker. |

- SMTP: `smtp.gmail.com:587` por defecto (ADR-020); para otro, anteponer `EMAIL_HOST=... EMAIL_PORT=...` al comando `env`.
- Nginx público: `simalab-api-nginx-1`, archivo `cuerpo_simalab.conf`. El proxy de la UNSCH termina TLS, por eso se envía `X-Forwarded-Proto: https`.
- La conexión de red se pierde si se **recrea** el nginx público: volver a ejecutar `edge`.
- Si el proyecto del nginx público sobrescribe `cuerpo_simalab.conf` al actualizarse, volver a ejecutar `edge`.

### Pruebas del script

`backend/tests/unit/test_install_script.py`, montando `deploy/` en el contenedor:

```
docker compose -f docker-compose.dev.yml run --rm -v "$PWD/deploy:/deploy:ro" -e DEPLOY_DIR=/deploy backend pytest tests/unit/test_install_script.py --no-cov
```
