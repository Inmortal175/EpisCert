import { apiClient } from "@/lib/api-client";
import { apiBaseUrl } from "@/lib/config";
import type { components } from "@/lib/types";

export type Enrollment = components["schemas"]["EnrollmentRead"];
export type EnrollmentWrite = components["schemas"]["EnrollmentWrite"];
export type EnrollmentList = components["schemas"]["EnrollmentList"];
export type EnrollmentStatus = components["schemas"]["EnrollmentStatus"];
export type PersonEnrollment =
  components["schemas"]["PersonEnrollmentRead"];
export type PersonEnrollmentStatus =
  components["schemas"]["PersonEnrollmentStatus"];
export type PersonEnrollmentList =
  components["schemas"]["PersonEnrollmentList"];
export type IngestionReport = components["schemas"]["IngestionReport"];
export type BatchResult = components["schemas"]["BatchResult"];
export type IssueAccepted = components["schemas"]["IssueAccepted"];

export interface ListEnrollmentsParams {
  page?: number;
  pageSize?: number;
  certificateTypeId?: string;
  status?: EnrollmentStatus;
}

export async function listEnrollments(
  params: ListEnrollmentsParams = {},
): Promise<EnrollmentList> {
  const { data } = await apiClient.GET("/enrollments", {
    params: {
      query: {
        page: params.page,
        page_size: params.pageSize,
        certificate_type_id: params.certificateTypeId,
        status: params.status,
      },
    },
  });
  return data ?? { results: [] };
}

export async function retrieveEnrollment(id: string): Promise<Enrollment> {
  const { data } = await apiClient.GET("/enrollments/{id}", {
    params: { path: { id } },
  });
  return data as Enrollment;
}

export async function createEnrollment(
  body: EnrollmentWrite,
): Promise<Enrollment> {
  const { data } = await apiClient.POST("/enrollments", { body });
  return data as Enrollment;
}

export async function updateEnrollment(
  id: string,
  body: { name?: string; issue_date?: string | null },
): Promise<Enrollment> {
  const { data } = await apiClient.PATCH("/enrollments/{id}", {
    params: { path: { id } },
    body,
  });
  return data as Enrollment;
}

export async function updatePersonEnrollmentRowData(
  enrollmentId: string,
  personEnrollmentId: string,
  rowData: Record<string, unknown>,
): Promise<PersonEnrollment> {
  const { data } = await apiClient.PATCH(
    "/enrollments/{id}/person-enrollments/{person_enrollment_id}",
    {
      params: {
        path: { id: enrollmentId, person_enrollment_id: personEnrollmentId },
      },
      body: { row_data: rowData },
    },
  );
  return data as PersonEnrollment;
}

export async function listPersonEnrollments(
  id: string,
  params: {
    page?: number;
    pageSize?: number;
    status?: PersonEnrollmentStatus;
    dni?: string;
  } = {},
): Promise<PersonEnrollmentList> {
  const { data } = await apiClient.GET(
    "/enrollments/{id}/person-enrollments",
    {
      params: {
        path: { id },
        query: {
          page: params.page,
          page_size: params.pageSize,
          status: params.status,
          dni: params.dni || undefined,
        },
      },
    },
  );
  return data ?? { results: [] };
}

type UploadBody = {
  file: string;
  mapping: string;
};

export async function uploadEnrollmentExcel(
  id: string,
  file: File,
  mapping: Record<string, string>,
): Promise<IngestionReport> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("mapping", JSON.stringify(mapping));
  const { data } = await apiClient.POST("/enrollments/{id}/upload", {
    params: { path: { id } },
    body: formData as unknown as UploadBody,
  });
  return data as IngestionReport;
}

export function enrollmentErrorsCsvUrl(
  id: string,
  batchId: string,
): string {
  return `${apiBaseUrl()}/enrollments/${id}/batches/${batchId}/errors.csv`;
}

export function enrollmentTemplateUrl(id: string): string {
  return `${apiBaseUrl()}/enrollments/${id}/template.xlsx`;
}

export async function addEnrollmentParticipant(
  id: string,
  values: Record<string, string>,
): Promise<PersonEnrollment> {
  const { data } = await apiClient.POST("/enrollments/{id}/participants", {
    params: { path: { id } },
    body: { values },
  });
  return data as PersonEnrollment;
}

export async function markEnrollmentReady(id: string): Promise<Enrollment> {
  const { data } = await apiClient.POST("/enrollments/{id}/mark-ready", {
    params: { path: { id } },
  });
  return data as Enrollment;
}

// 200: lote pequeño emitido en la misma petición; 202: encolado (RN-09.12).
export async function issueEnrollment(
  id: string,
): Promise<BatchResult | IssueAccepted> {
  const { data } = await apiClient.POST("/enrollments/{id}/issue", {
    params: { path: { id } },
  });
  return data as BatchResult | IssueAccepted;
}

export async function retryPersonEnrollment(
  enrollmentId: string,
  personEnrollmentId: string,
): Promise<PersonEnrollment> {
  const { data } = await apiClient.POST(
    "/enrollments/{id}/person-enrollments/{person_enrollment_id}/retry",
    {
      params: {
        path: { id: enrollmentId, person_enrollment_id: personEnrollmentId },
      },
    },
  );
  return data as PersonEnrollment;
}
