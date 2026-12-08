/**
 * API resource helpers para ThemeSettings (RF-24).
 * Patrón: reusable hooks + pure fetchers.
 */

import { z } from "zod";

import { apiBaseUrl } from "@/lib/config";
import { fetchWithSession } from "@/lib/session";

/**
 * Schema de lectura: lo que devuelve GET /api/v1/theme-settings (admin)
 * y GET /api/v1/public/theme-settings (público).
 */
export const ThemeSettingsReadSchema = z.object({
  primary_color: z.string().regex(/^#[0-9A-Fa-f]{6}$/),
  logo_url: z.string(),
  logo_is_default: z.boolean().optional(),
  // DRF devuelve offsets (-05:00); z.string().datetime() solo acepta Z.
  updated_at: z.string(),
});
export type ThemeSettingsRead = z.infer<typeof ThemeSettingsReadSchema>;

/**
 * Schema de escritura: lo que PUT /api/v1/theme-settings espera (admin).
 */
export const ThemeSettingsWriteSchema = z.object({
  primary_color: z.string().regex(/^#[0-9A-Fa-f]{6}$/).optional(),
  logo_asset_id: z.string().uuid().nullable().optional(),
});
export type ThemeSettingsWrite = z.infer<typeof ThemeSettingsWriteSchema>;

/**
 * GET /api/v1/theme-settings (autenticado, admin).
 * Retorna la configuración actual del tema.
 */
export async function getThemeSettings(): Promise<ThemeSettingsRead> {
  const response = await fetchWithSession(`${apiBaseUrl()}/theme-settings`);
  if (!response.ok) {
    throw new Error(`Failed to fetch theme settings: ${response.statusText}`);
  }
  const data = await response.json();
  return ThemeSettingsReadSchema.parse(data);
}

/**
 * GET /api/v1/public/theme-settings (sin autenticación, público).
 * Retorna solo primary_color + logo_url (sin binarios).
 * Incluye cache: revalidate=60 segundos.
 */
export async function getPublicThemeSettings(): Promise<ThemeSettingsRead> {
  const response = await fetch(`${apiBaseUrl()}/public/theme-settings`, {
    next: { revalidate: 60 }, // Next.js: revalidar cada 60s en servidor
  });
  if (!response.ok) {
    throw new Error(
      `Failed to fetch public theme settings: ${response.statusText}`
    );
  }
  const data = await response.json();
  return ThemeSettingsReadSchema.parse(data);
}

/**
 * PUT /api/v1/theme-settings (autenticado, admin).
 * Actualiza primary_color y/o logo_asset_id.
 */
export async function updateThemeSettings(
  payload: ThemeSettingsWrite
): Promise<ThemeSettingsRead> {
  const response = await fetchWithSession(`${apiBaseUrl()}/theme-settings`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const error = await response.json();
    throw new Error(
      `Failed to update theme settings: ${JSON.stringify(error)}`
    );
  }
  const data = await response.json();
  return ThemeSettingsReadSchema.parse(data);
}
