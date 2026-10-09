import { apiClient } from "@/lib/api-client";
import type { components } from "@/lib/types";

export type Certificate = components["schemas"]["CertificateRead"];
export type CertificateList = components["schemas"]["CertificateReadList"];
export type CertificateStatus = "issued" | "revoked";

export interface ListCertificatesParams {
  page?: number;
  pageSize?: number;
  certificateTypeId?: string;
  status?: CertificateStatus;
  personEnrollmentId?: string;
}

export async function listCertificates(
  params: ListCertificatesParams = {},
): Promise<CertificateList> {
  const { data } = await apiClient.GET("/certificates", {
    params: {
      query: {
        page: params.page,
        page_size: params.pageSize,
        certificate_type_id: params.certificateTypeId,
        status: params.status,
        person_enrollment_id: params.personEnrollmentId,
      },
    },
  });
  return data ?? { results: [] };
}

export async function retrieveCertificate(id: string): Promise<Certificate> {
  const { data } = await apiClient.GET("/certificates/{id}", {
    params: { path: { id } },
  });
  return data as Certificate;
}

export async function revokeCertificate(
  id: string,
  reason: string,
): Promise<void> {
  await apiClient.POST("/certificates/{id}/revoke", {
    params: { path: { id } },
    body: { reason },
  });
}

export function certificateDownloadUrl(id: string): string {
  const base = process.env.NEXT_PUBLIC_API_URL ?? "/api/v1";
  return `${base.replace(/\/$/, "")}/certificates/${id}/download`;
}

export async function fetchCertificatePdf(id: string): Promise<ArrayBuffer> {
  const { data } = await apiClient.GET("/certificates/{id}/download", {
    params: { path: { id } },
    parseAs: "arrayBuffer",
  });
  return data as ArrayBuffer;
}

/**
 * Descarga el PDF de un certificado con el token opaco del QR.
 * Endpoint público (RF-15, RN-15.3): no requiere sesión de administrador.
 */
export async function fetchPublicCertificatePdf(
  token: string,
): Promise<ArrayBuffer> {
  const { data } = await apiClient.GET(
    "/public/certificates/{token}/download",
    {
      params: { path: { token } },
      parseAs: "arrayBuffer",
    },
  );
  return data as ArrayBuffer;
}
