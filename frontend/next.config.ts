import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";

import { securityHeaders } from "./lib/security-headers";

const withNextIntl = createNextIntlPlugin("./i18n/request.ts");

// Base path público de la app (p. ej. `/cert`). Vacío = raíz del dominio.
// Se lee en build time: cambiarlo exige reconstruir la imagen.
const rawBasePath = process.env.APP_BASE_PATH ?? "";
if (rawBasePath !== "" && !/^\/[A-Za-z0-9._~-]+(\/[A-Za-z0-9._~-]+)*$/.test(rawBasePath)) {
  throw new Error(
    `APP_BASE_PATH inválido: "${rawBasePath}". Debe ser vacío o empezar por "/" sin barra final.`,
  );
}
const basePath = rawBasePath;

// Same-origin reverse proxy (ADR-017): el navegador llama a `${basePath}/api/v1/*`
// en su propio origen y Next reenvía al backend. Así las cookies httpOnly
// SameSite=Strict funcionan sin CORS.
const backendUrl = process.env.BACKEND_URL;
// En Cloudflare el proxy lo hace `middleware.ts` en tiempo de ejecución (RNF-30), así que
// la variable no es necesaria al compilar.
const isCloudflare = process.env.DEPLOY_TARGET === "cloudflare";
if (!backendUrl && !isCloudflare) {
  throw new Error("BACKEND_URL no está configurada (se necesita en build time para el rewrite).");
}

const nextConfig: NextConfig = {
  reactStrictMode: true,
  basePath,
  // `standalone` es para la imagen Docker; el adaptador de Cloudflare genera su propio paquete.
  ...(process.env.DEPLOY_TARGET === "cloudflare" ? {} : { output: "standalone" as const }),
  poweredByHeader: false,
  env: {
    NEXT_PUBLIC_API_URL: `${basePath}/api/v1`,
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: securityHeaders(process.env.NODE_ENV === "production"),
      },
    ];
  },
  async rewrites() {
    if (!backendUrl) {
      return [];
    }
    return [
      {
        source: "/api/v1/:path*",
        destination: `${backendUrl.replace(/\/$/, "")}/api/v1/:path*`,
      },
    ];
  },
};

export default withNextIntl(nextConfig);
