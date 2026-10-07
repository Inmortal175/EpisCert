import { apiClient } from "@/lib/api-client";
import type { components } from "@/lib/types";

export type EmailSettings = components["schemas"]["EmailSettingsRead"];
export type EmailSettingsWrite = components["schemas"]["EmailSettingsWrite"];
export type EmailTestResult = components["schemas"]["EmailTestResult"];
export type EmailBatchResult = components["schemas"]["EmailBatchResult"];
export type EmailLog = components["schemas"]["EmailLogRead"];
export type EmailLogList = components["schemas"]["EmailLogList"];

export async function getEmailSettings(): Promise<EmailSettings> {
  const { data } = await apiClient.GET("/email-settings");
  return data as EmailSettings;
}

export async function updateEmailSettings(
  body: Partial<EmailSettingsWrite>,
): Promise<EmailSettings> {
  const { data } = await apiClient.PUT("/email-settings", {
    body: body as EmailSettingsWrite,
  });
  return data as EmailSettings;
}

export async function testEmailSettings(to: string): Promise<EmailTestResult> {
  const { data } = await apiClient.POST("/email-settings/test", {
    body: { to },
  });
  return data as EmailTestResult;
}

export async function sendEnrollmentEmails(
  enrollmentId: string,
  force = false,
): Promise<EmailBatchResult> {
  const { data } = await apiClient.POST("/enrollments/{id}/send-emails", {
    params: { path: { id: enrollmentId } },
    body: { only_pending: true, force },
  });
  return data as EmailBatchResult;
}

export interface ListEmailLogsParams {
  page?: number;
  pageSize?: number;
  enrollmentId?: string;
  status?: "sent" | "error" | "skipped";
}

export async function listEmailLogs(
  params: ListEmailLogsParams = {},
): Promise<EmailLogList> {
  const { data } = await apiClient.GET("/email-logs", {
    params: {
      query: {
        page: params.page,
        page_size: params.pageSize,
        enrollment_id: params.enrollmentId,
        status: params.status,
      },
    },
  });
  return data ?? { results: [] };
}
