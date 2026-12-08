/**
 * Configuración pública del frontend.
 *
 * `NEXT_PUBLIC_*` se incrusta en build time. No hay valores por defecto:
 * si falta la variable, la app falla de forma explícita en lugar de llamar
 * a una ruta equivocada (por ejemplo `/api/v1` fuera del base path).
 */

/** Base del API same-origin, incluyendo el base path (p. ej. `/cert/api/v1`). */
export function apiBaseUrl(): string {
  const value = process.env.NEXT_PUBLIC_API_URL;
  if (!value) {
    throw new Error("NEXT_PUBLIC_API_URL no está configurada");
  }
  return value.replace(/\/$/, "");
}

/**
 * Ruta (página o archivo de `public/`) bajo el base path (p. ej. `/cert/logo.svg`).
 * Next no reescribe cadenas sueltas (`img src`, worker de pdf.js), así que se
 * antepone el base path, derivado de `NEXT_PUBLIC_API_URL` (T-240).
 */
export function withBasePath(path: string): string {
  const basePath = apiBaseUrl().replace(/\/api\/v1$/, "");
  return `${basePath}${path}`;
}
