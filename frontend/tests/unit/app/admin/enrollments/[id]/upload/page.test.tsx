import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("next/navigation", () => ({
  useParams: () => ({ id: "e1" }),
}));

vi.mock("@/components/admin/enrollments/excel-upload-form", () => ({
  ExcelUploadForm: () => <div data-testid="upload-form" />,
}));

vi.mock("@/components/admin/enrollments/participant-form", () => ({
  ParticipantForm: () => <div data-testid="participant-form" />,
}));

vi.mock("@/lib/api/resources", () => ({
  retrieveEnrollment: vi.fn(),
}));

import EnrollmentUploadPage from "@/app/admin/enrollments/[id]/upload/page";
import { retrieveEnrollment } from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const retrieveMock = retrieveEnrollment as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  retrieveMock.mockResolvedValue({
    id: "e1",
    certificate_type_id: "ct1",
    name: "Promo",
    status: "draft",
    created_at: "2026-01-01T00:00:00Z",
  });
});

describe("EnrollmentUploadPage", () => {
  it("carga el formulario de subida", async () => {
    renderWithIntl(<EnrollmentUploadPage />);
    expect(
      await screen.findByRole("heading", { level: 1, name: "Cargar participantes" }),
    ).toBeInTheDocument();
    expect(screen.getByTestId("upload-form")).toBeInTheDocument();
  });
});
