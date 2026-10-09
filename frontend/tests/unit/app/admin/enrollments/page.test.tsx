import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listEnrollments: vi.fn(),
}));

import EnrollmentsPage from "@/app/admin/enrollments/page";
import { listEnrollments } from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const listMock = listEnrollments as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("EnrollmentsPage", () => {
  it("lista las promociones con su estado", async () => {
    listMock.mockResolvedValue({
      results: [
        {
          id: "e1",
          certificate_type_id: "ct1",
          name: "Promo 2026",
          status: "ready",
          created_at: "2026-01-01T00:00:00Z",
        },
      ],
      total_pages: 1,
    });

    renderWithIntl(<EnrollmentsPage />);

    expect(await screen.findByText("Promo 2026")).toBeInTheDocument();
    expect(screen.getByText("Lista")).toBeInTheDocument();
  });
});
