import { apiClient } from "@/lib/api-client";
import type { components } from "@/lib/types";

export type CertificateType = components["schemas"]["CertificateTypeRead"];
export type CertificateTypeWrite = components["schemas"]["CertificateTypeWrite"];
export type CertificateTypeList = components["schemas"]["CertificateTypeList"];
export type FieldDefinition = components["schemas"]["FieldDefinitionRead"];
export type FieldDefinitionWrite =
  components["schemas"]["FieldDefinitionWrite"];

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

export async function createFieldDefinition(
  certificateTypeId: string,
  body: FieldDefinitionWrite,
): Promise<FieldDefinition> {
  const { data } = await apiClient.POST("/certificate-types/{id}/fields", {
    params: { path: { id: certificateTypeId } },
    body,
  });
  return data as FieldDefinition;
}

export async function updateFieldDefinition(
  certificateTypeId: string,
  fieldId: string,
  body: FieldDefinitionWrite,
): Promise<FieldDefinition> {
  const { data } = await apiClient.PATCH(
    "/certificate-types/{id}/fields/{field_id}",
    { params: { path: { id: certificateTypeId, field_id: fieldId } }, body },
  );
  return data as FieldDefinition;
}

export async function deleteFieldDefinition(
  certificateTypeId: string,
  fieldId: string,
): Promise<void> {
  await apiClient.DELETE("/certificate-types/{id}/fields/{field_id}", {
    params: { path: { id: certificateTypeId, field_id: fieldId } },
  });
}
