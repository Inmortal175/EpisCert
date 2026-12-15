# Prueba de viabilidad: backend en Cloudflare Containers

Objetivo: saber, **antes de reescribir nada**, si un contenedor de Cloudflare puede hacer lo que el backend
necesita. La documentación no confirma tres cosas y cada una bloquearía el diseño si fallara:

| Destino | Para qué lo usa el backend | Si falla |
|---|---|---|
| PlanetScale Postgres (TCP 5432 y 6432) | Toda la persistencia y la caché | No se puede conectar directo; habría que usar otro camino |
| SMTP (TCP 587) | Correo de certificados | Enviar por una API HTTP en lugar de SMTP |
| `ocsp.reniec.gob.pe:80` | Revocación de certificados | Sin consulta de revocación en línea |

## Qué hace la sonda

`probe/server.py` es un servidor HTTP mínimo (sin dependencias) con dos rutas:

- `GET /health` → `ok`
- `GET /probe` → JSON con DNS, conexión TCP y tiempo de cada destino

Destinos fijos: `smtp.gmail.com:587`, `ocsp.reniec.gob.pe:80`, `example.com:443`. Agrega los tuyos con la
variable `PROBE_TARGETS`, por ejemplo `<host-de-planetscale>:5432,<host-de-planetscale>:6432`.

Verificada en local: los tres destinos fijos responden desde un contenedor Docker normal.

## Cómo correrla en Cloudflare

Requiere el plan **Workers Paid** (5 USD/mes) y Docker en tu equipo (`wrangler deploy` construye la imagen
localmente). La configuración de wrangler para contenedores cambió entre versiones de la documentación, así
que **no la escribí a mano**: parte de la plantilla oficial.

1. Crea el proyecto con la plantilla oficial de contenedores de Cloudflare
   (`npm create cloudflare@latest`, plantilla `containers-template`) en una carpeta fuera de este repositorio.
2. Reemplaza el contenido de su carpeta de contenedor por `probe/server.py` y `probe/Dockerfile`.
3. Activa la salida a internet: `enableInternet: true` en la clase del contenedor o en `container.start()`,
   según use la plantilla (con la API actual el valor por defecto es `false`). Para probar otros destinos,
   agrégalos a `DEFAULT_TARGETS` en tu copia de `server.py`.
4. `npx wrangler login` y `npx wrangler deploy`. Espera unos minutos tras el primer despliegue.
5. Abre `https://<tu-worker>.workers.dev/probe` y revisa cada destino.

> Esto es una excepción a la regla «todo en Docker» de AGENTS.md: `wrangler login` y `wrangler deploy`
> necesitan tu sesión de Cloudflare y acceso a Docker. Decide si lo corres en el host o montando el socket
> de Docker en un contenedor de Node.

## Cómo leer el resultado

- Todo `ok: true` → seguimos con el diseño (backend en contenedor y PlanetScale).
- `stage: "dns"` o `"tcp"` con error en Postgres → el diseño cambia: hay que evaluar otro proveedor
  para el backend o un adaptador HTTP para esas conexiones.
- Solo falla SMTP → el correo pasa a una API HTTP, sin tocar el resto.

## Sonda de D1 local (T-292)

`make d1-probe` (solo Docker, sin cuenta). Termina con código 1 si alguna comprobación falla; los resultados
están en `docs/adr/ADR-029-cloudflare-d1.md`. `d1-probe/worker.js` ejecuta SQL sin autenticación: no desplegarlo.
