import { defineCloudflareConfig } from "@opennextjs/cloudflare";

// Configuración mínima del adaptador de Cloudflare. Sin caché incremental externa:
// las páginas públicas se renderizan en cada petición y el backend (Django) es la
// fuente de verdad, con su propio caché de verificación (ADR-026).
export default defineCloudflareConfig();
