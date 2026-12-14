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
  retryPersonEnrollment,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const enrollmentMock = retrieveEnrollment as unknown as Mock;
const peopleMock = listPersonEnrollments as unknown as Mock;
const fieldsMock = listFieldDefinitions as unknown as Mock;
const retryMock = retryPersonEnrollment as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  fieldsMock.mockResolvedValue([
    { id: "f1", key: "dni", label: "DNI", required: true },
  ]);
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
          full_name: "Ana Pérez",
          dni: "12345678",
        },
      ],
      count: 1,
      total_pages: 1,
    });

    renderWithIntl(<EnrollmentDetailPage />);

    // El nombre aparece en el breadcrumb y en la descripción del encabezado.
    expect(await screen.findAllByText("Promoción 2026")).toHaveLength(2);
    expect(await screen.findByText("Pendiente")).toBeInTheDocument();
    expect(await screen.findByText("Ana Pérez")).toBeInTheDocument();
    expect(screen.getByText("12345678")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Agregar asistente" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: /Descargar plantilla/ }),
    ).toHaveAttribute(
      "href",
      "/api/v1/enrollments/e1/template.xlsx",
    );
  });

  it("permite reintentar un participante con error", async () => {
    enrollmentMock.mockResolvedValue({
      id: "e1",
      certificate_type_id: "c1",
      name: "Promoción 2026",
      status: "issued",
      issue_date: null,
      created_at: "2026-01-01T00:00:00Z",
      counts: { total: 1, pending: 0, issued: 0, error: 1, skipped: 0 },
    });
    peopleMock.mockResolvedValue({
      results: [
        {
          id: "pe1",
          person_id: "11111111-1111-1111-1111-111111111111",
          source_row: 1,
          status: "error",
          full_name: "Ana Pérez",
          dni: "12345678",
          error_message: "boom",
        },
      ],
      total_pages: 1,
    });
    retryMock.mockResolvedValue({});

    renderWithIntl(<EnrollmentDetailPage />);

    fireEvent.click(await screen.findByRole("button", { name: "Reintentar" }));

    await waitFor(() => expect(retryMock).toHaveBeenCalledWith("e1", "pe1"));
  });
});
