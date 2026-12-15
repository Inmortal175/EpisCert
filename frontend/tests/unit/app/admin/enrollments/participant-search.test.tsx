import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/components/admin/signing/order-panel", () => ({ OrderPanel: () => null }));
vi.mock("next/navigation", () => ({
  useParams: () => ({ id: "e1" }),
}));

vi.mock("@/lib/api/resources", () => ({
  retrieveEnrollment: vi.fn(),
  listPersonEnrollments: vi.fn(),
  listFieldDefinitions: vi.fn(),
  updatePerson: vi.fn(),
  updatePersonEnrollmentRowData: vi.fn(),
  retryPersonEnrollment: vi.fn(),
  enrollmentTemplateUrl: (id: string) =>
    `/api/v1/enrollments/${id}/template.xlsx`,
}));

import EnrollmentDetailPage from "@/app/admin/enrollments/[id]/page";
import {
  listFieldDefinitions,
  listPersonEnrollments,
  retrieveEnrollment,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const peopleMock = listPersonEnrollments as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  (listFieldDefinitions as unknown as Mock).mockResolvedValue([]);
  (retrieveEnrollment as unknown as Mock).mockResolvedValue({
    id: "e1",
    certificate_type_id: "c1",
    name: "Promoción 2026",
    status: "ready",
    created_at: "2026-01-01T00:00:00Z",
    counts: {},
  });
  peopleMock.mockResolvedValue({ results: [], count: 0, total_pages: 1 });
});

describe("Búsqueda de participantes por DNI (RN-03.8)", () => {
  it("pide al servidor las inscripciones del DNI escrito", async () => {
    renderWithIntl(<EnrollmentDetailPage />);
    const search = await screen.findByRole("searchbox", { name: "Buscar por DNI" });

    fireEvent.change(search, { target: { value: "7177" } });

    await waitFor(() =>
      expect(peopleMock).toHaveBeenLastCalledWith("e1", {
        page: 1,
        pageSize: 10,
        dni: "7177",
      }),
    );
  });
});
