import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";

const withNextIntl = createNextIntlPlugin("./i18n/request.ts");

// Same-origin reverse proxy (ADR-017): el navegador siempre llama a
// `/api/v1/*` en su propio origen y Next reenvía al backend. Así las
// cookies httpOnly SameSite=Strict funcionan en dev, E2E y prod sin CORS.
const backendUrl = process.env.BACKEND_URL ?? "http://backend:8000";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${backendUrl}/api/v1/:path*`,
      },
    ];
  },
};

export default withNextIntl(nextConfig);
