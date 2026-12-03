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
