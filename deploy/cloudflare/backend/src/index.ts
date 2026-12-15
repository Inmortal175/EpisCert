// Worker que aloja el backend de Django en Cloudflare Containers (ADR-029).
// El contenedor llega a D1 por `http://d1.internal`: el outbound handler atiende esa
// dirección con la pasarela y no sale a Internet. Nada más lo alcanza.
import { Container, getContainer } from "@cloudflare/containers";

// Obligatorio para que el outbound handler (D1) pueda interceptar al contenedor.
export { ContainerProxy } from "@cloudflare/containers";

import { handle } from "../../d1-gateway/gateway.js";

interface Env {
  BACKEND: DurableObjectNamespace<Backend>;
  DB: D1Database;
  [name: string]: unknown;
}

// Variables que el Worker entrega al contenedor (secretos y configuración).
const PASSED = [
  "SECRET_KEY", "JWT_SIGNING_KEY", "DJANGO_FERNET_KEY", "EDGE_SECRET", "QUEUE_SECRET",
  "ALLOWED_HOSTS", "CSRF_TRUSTED_ORIGINS", "CORS_ALLOWED_ORIGINS", "PUBLIC_BASE_URL",
  "CF_ACCOUNT_ID", "CF_QUEUE_ID", "CF_QUEUES_API_TOKEN",
  "S3_BUCKET", "S3_ENDPOINT_URL", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY",
  "SIGNING_TRUST_ROOTS_DIR", "SIGNING_FETCH_REVOCATION", "DIAGNOSTIC_ERRORS",
] as const;

// Atiende `http://d1.internal`: el contenedor llega a D1 solo por aquí.
const d1Outbound = async (request: Request, env: Env) => {
  const path = new URL(request.url).pathname;
  try {
    const response = await handle(request, env);
    // Solo se registran los fallos (nunca el SQL ni los parámetros, que llevan datos).
    if (response.status >= 400) {
      console.error("d1: respuesta", response.status, path);
    } else if (path !== "/") {
      const body = await response.clone().text();
      if (body.startsWith('{"ok":false')) console.error("d1: error de la consulta", path, body.slice(0, 300));
    }
    return response;
  } catch (error) {
    console.error("d1: excepción", path, String(error));
    return new Response(JSON.stringify({ ok: false, error: String(error) }), {
      status: 500,
      headers: { "Content-Type": "application/json" },
    });
  }
};

export class Backend extends Container<Env> {
  defaultPort = 8000;
  sleepAfter = "15m";
  enableInternet = true; // RENIEC (OCSP/CRL) y SMTP; D1 no pasa por aquí

  override onStart(): void {
    console.log("contenedor iniciado");
  }

  override onStop(): void {
    console.log("contenedor detenido");
  }

  override onError(error: unknown): void {
    console.error("contenedor con error:", String(error));
  }

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    const values: Record<string, string> = {
      DJANGO_SETTINGS_MODULE: "config.settings.prod",
      D1_GATEWAY_URL: "http://d1.internal",
      ISSUANCE_QUEUE: "cloudflare",
      STORAGE_BACKEND: "s3",
      S3_REGION: "auto",
      CACHE_BACKEND: "database",
      WEB_CONCURRENCY: "2",
      GUNICORN_CMD_ARGS: "--timeout 120",
    };
    for (const name of PASSED) {
      const value = env[name];
      if (typeof value === "string" && value !== "") values[name] = value;
    }
    this.envVars = values;
  }
}

// OJO: se asigna después de la clase y no como `static outboundByHost = ...` dentro de ella.
// Un campo estático *define* una propiedad propia y se salta el setter del paquete, que es
// quien registra los manejadores: sin registro, la petición a d1.internal sale a Internet y
// falla con un 530. La asignación sí pasa por el setter.
Backend.outboundByHost = { "d1.internal": d1Outbound };

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    return getContainer(env.BACKEND, "main").fetch(request);
  },
};
