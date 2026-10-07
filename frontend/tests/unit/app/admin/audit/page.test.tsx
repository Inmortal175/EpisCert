import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listAuditLogs: vi.fn(),
}));

import AuditPage from "@/app/admin/audit/page";
import { listAuditLogs } from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const listMock = listAuditLogs as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("AuditPage", () => {
  it("renderiza los registros de auditoría", async () => {
    listMock.mockResolvedValue({
      results: [
        {
          id: "1",
          action: "certificate_revoked",
          entity_type: "certificate",
          actor: "admin",
          created_at: "2026-01-01T00:00:00Z",
        },
      ],
      count: 1,
      total_pages: 1,
    });

    renderWithIntl(<AuditPage />);

    expect(await screen.findByText("certificate_revoked")).toBeInTheDocument();
    expect(screen.getByText("certificate")).toBeInTheDocument();
  });
});
