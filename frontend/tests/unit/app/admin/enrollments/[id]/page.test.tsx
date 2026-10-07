import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("next/navigation", () => ({
  useParams: () => ({ id: "e1" }),
}));

vi.mock("@/lib/api/resources", () => ({
  retrieveEnrollment: vi.fn(),
  listPersonEnrollments: vi.fn(),
}));

import EnrollmentDetailPage from "@/app/admin/enrollments/[id]/page";
import {
  listPersonEnrollments,
  retrieveEnrollment,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const enrollmentMock = retrieveEnrollment as unknown as Mock;
const peopleMock = listPersonEnrollments as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("EnrollmentDetailPage", () => {
  it("muestra los conteos y las inscripciones", async () => {
    enrollmentMock.mockResolvedValue({
      id: "e1",
      certificate_type_id: "c1",
      name: "Promoción 2026",
      status: "ready",
      issue_date: null,
      created_at: "2026-01-01T00:00:00Z",
      counts: { total: 1, pending: 1, issued: 0, error: 0, skipped: 0 },
    });
    peopleMock.mockResolvedValue({
      results: [
        {
          id: "pe1",
          person_id: "11111111-1111-1111-1111-111111111111",
          source_row: 1,
          status: "pending",
        },
      ],
      count: 1,
      total_pages: 1,
    });

    renderWithIntl(<EnrollmentDetailPage />);

    expect(await screen.findByText("Promoción 2026")).toBeInTheDocument();
    expect(await screen.findByText("Pendiente")).toBeInTheDocument();
  });
});
