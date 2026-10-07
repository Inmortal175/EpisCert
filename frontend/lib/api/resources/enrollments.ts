import { apiClient } from "@/lib/api-client";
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

export async function listPersonEnrollments(
  id: string,
  params: { page?: number; pageSize?: number } = {},
): Promise<PersonEnrollmentList> {
  const { data } = await apiClient.GET(
    "/enrollments/{id}/person-enrollments",
    {
      params: {
        path: { id },
        query: { page: params.page, page_size: params.pageSize },
      },
    },
  );
  return data ?? { results: [] };
}
