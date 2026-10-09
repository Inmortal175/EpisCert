import { apiClient } from "@/lib/api-client";
import type { components } from "@/lib/types";

export type Template = components["schemas"]["TemplateRead"];
export type TemplateList = components["schemas"]["TemplateList"];
export type TemplateWrite = components["schemas"]["TemplateWrite"];

export interface ListTemplatesParams {
  page?: number;
  pageSize?: number;
  certificateTypeId?: string;
}

export async function listTemplates(
  params: ListTemplatesParams = {},
): Promise<TemplateList> {
  const { data } = await apiClient.GET("/templates", {
    params: {
      query: {
        page: params.page,
        page_size: params.pageSize,
        certificate_type_id: params.certificateTypeId,
      },
    },
  });
  return data ?? { results: [] };
}

export async function createTemplate(
  body: TemplateWrite,
): Promise<Template> {
  const { data } = await apiClient.POST("/templates", { body });
  return data as Template;
}

export async function getTemplate(id: string): Promise<Template> {
  const { data } = await apiClient.GET("/templates/{id}", {
    params: { path: { id } },
  });
  return data as Template;
}

export async function updateTemplate(
  id: string,
  body: { name?: string; active?: boolean },
): Promise<Template> {
  const { data } = await apiClient.PATCH("/templates/{id}", {
    params: { path: { id } },
    body,
  });
  return data as Template;
}
