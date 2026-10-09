import { apiClient } from "@/lib/api-client";
import type { components } from "@/lib/types";

export type TemplateVersion = components["schemas"]["TemplateVersionRead"];

type CreateVersionBody = {
  pdf: string;
  pdf_presigned?: boolean;
};

export async function listTemplateVersions(
  templateId: string,
): Promise<TemplateVersion[]> {
  const { data } = await apiClient.GET("/templates/{id}/versions", {
    params: { path: { id: templateId } },
  });
  return data ?? [];
}

export async function getTemplateVersion(
  id: string,
): Promise<TemplateVersion> {
  const { data } = await apiClient.GET("/template-versions/{id}", {
    params: { path: { id } },
  });
  return data as TemplateVersion;
}

export async function createTemplateVersion(
  templateId: string,
  pdf: File | Blob,
  pdfPresigned = false,
): Promise<TemplateVersion> {
  const formData = new FormData();
  formData.append("pdf", pdf);
  formData.append("pdf_presigned", String(pdfPresigned));
  const { data } = await apiClient.POST("/templates/{id}/versions", {
    params: { path: { id: templateId } },
    body: formData as unknown as CreateVersionBody,
  });
  return data as TemplateVersion;
}

export async function fetchTemplateVersionPdf(
  id: string,
): Promise<ArrayBuffer> {
  const { data } = await apiClient.GET("/template-versions/{id}/pdf", {
    params: { path: { id } },
    parseAs: "arrayBuffer",
  });
  return data as ArrayBuffer;
}

export async function deleteTemplateVersion(id: string): Promise<void> {
  await apiClient.DELETE("/template-versions/{id}", {
    params: { path: { id } },
  });
}

export async function publishTemplateVersion(
  id: string,
): Promise<TemplateVersion> {
  const { data } = await apiClient.POST("/template-versions/{id}/publish", {
    params: { path: { id } },
  });
  return data as TemplateVersion;
}

export async function activateTemplateVersion(
  id: string,
): Promise<TemplateVersion> {
  const { data } = await apiClient.POST("/template-versions/{id}/activate", {
    params: { path: { id } },
  });
  return data as TemplateVersion;
}

export async function previewTemplateVersion(
  id: string,
  sampleData: Record<string, unknown>,
): Promise<ArrayBuffer> {
  const { data } = await apiClient.POST("/template-versions/{id}/preview", {
    params: { path: { id } },
    body: { sample_data: sampleData },
    parseAs: "arrayBuffer",
  });
  return data as ArrayBuffer;
}
