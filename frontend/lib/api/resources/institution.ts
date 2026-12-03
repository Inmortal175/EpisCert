import { apiClient } from "@/lib/api-client";
import type { components } from "@/lib/types";

export type InstitutionSettings = components["schemas"]["InstitutionSettings"];
export type PublicInstitutionSettings =
  components["schemas"]["PublicInstitutionSettings"];

export async function retrieveInstitutionSettings(): Promise<InstitutionSettings> {
  const { data } = await apiClient.GET("/institution-settings");
  return data as InstitutionSettings;
}

export async function updateInstitutionSettings(
  body: InstitutionSettings,
): Promise<InstitutionSettings> {
  const { data } = await apiClient.PUT("/institution-settings", { body });
  return data as InstitutionSettings;
}

export async function retrievePublicInstitution(): Promise<PublicInstitutionSettings> {
  const { data } = await apiClient.GET("/public/institution-settings");
  return data as PublicInstitutionSettings;
}

/** HTML del correo de certificado con el borrador (RN-25.14). No guarda nada. */
export async function previewInstitutionEmail(
  body: InstitutionSettings,
): Promise<string> {
  const { data } = await apiClient.POST("/institution-settings/preview", {
    body,
    parseAs: "text",
  });
  return data as unknown as string;
}
