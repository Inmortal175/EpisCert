import { apiClient } from "@/lib/api-client";
import type { components } from "@/lib/types";

export type AuditLog = components["schemas"]["AuditLogRead"];
export type AuditLogList = components["schemas"]["AuditLogList"];

export interface ListAuditLogsParams {
  page?: number;
  pageSize?: number;
  action?: string;
  entityType?: string;
  from?: string;
  to?: string;
}

export async function listAuditLogs(
  params: ListAuditLogsParams = {},
): Promise<AuditLogList> {
  const { data } = await apiClient.GET("/audit-logs", {
    params: {
      query: {
        page: params.page,
        page_size: params.pageSize,
        action: params.action,
        entity_type: params.entityType,
        from: params.from,
        to: params.to,
      },
    },
  });
  return data ?? { results: [] };
}
