import { apiClient } from "@/lib/api-client";
import type { components } from "@/lib/types";

export type CertificateType = components["schemas"]["CertificateTypeRead"];
export type CertificateTypeWrite = components["schemas"]["CertificateTypeWrite"];
export type CertificateTypeList = components["schemas"]["CertificateTypeList"];
export type FieldDefinition = components["schemas"]["FieldDefinitionRead"];

export interface ListCertificateTypesParams {
  page?: number;
  pageSize?: number;
  active?: boolean;
}

export async function listCertificateTypes(
  params: ListCertificateTypesParams = {},
): Promise<CertificateTypeList> {
  const { data } = await apiClient.GET("/certificate-types", {
    params: {
      query: {
        page: params.page,
        page_size: params.pageSize,
        active: params.active,
      },
    },
  });
  return data ?? { results: [] };
}

export async function retrieveCertificateType(
  id: string,
): Promise<CertificateType> {
  const { data } = await apiClient.GET("/certificate-types/{id}", {
    params: { path: { id } },
  });
  return data as CertificateType;
}

export async function createCertificateType(
  body: CertificateTypeWrite,
): Promise<CertificateType> {
  const { data } = await apiClient.POST("/certificate-types", { body });
  return data as CertificateType;
}

export async function updateCertificateType(
  id: string,
  body: CertificateTypeWrite,
): Promise<CertificateType> {
  const { data } = await apiClient.PATCH("/certificate-types/{id}", {
    params: { path: { id } },
    body,
  });
  return data as CertificateType;
}

export async function deactivateCertificateType(id: string): Promise<void> {
  await apiClient.DELETE("/certificate-types/{id}", {
    params: { path: { id } },
  });
}

export async function listFieldDefinitions(
  certificateTypeId: string,
): Promise<FieldDefinition[]> {
  const { data } = await apiClient.GET("/certificate-types/{id}/fields", {
    params: { path: { id: certificateTypeId } },
  });
  return data ?? [];
}
