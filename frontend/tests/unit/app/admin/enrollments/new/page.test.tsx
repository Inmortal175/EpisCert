import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

const push = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push }),
}));

vi.mock("@/lib/api/resources", () => ({
  listCertificateTypes: vi.fn(),
  createEnrollment: vi.fn(),
}));

import NewEnrollmentPage from "@/app/admin/enrollments/new/page";
import {
  createEnrollment,
  listCertificateTypes,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const listMock = listCertificateTypes as unknown as Mock;
const createMock = createEnrollment as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  listMock.mockResolvedValue({
    results: [{ id: "ct1", name: "Python", active: true }],
  });
});

describe("NewEnrollmentPage", () => {
  it("renderiza el formulario", () => {
    renderWithIntl(<NewEnrollmentPage />);
    expect(
      screen.getByRole("heading", { level: 1, name: "Nueva promoción" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Nombre")).toBeInTheDocument();
  });

  it("valida antes de enviar", async () => {
    renderWithIntl(<NewEnrollmentPage />);

    fireEvent.click(screen.getByRole("button", { name: "Crear promoción" }));

    await waitFor(() =>
      expect(screen.getAllByRole("alert").length).toBeGreaterThan(0),
    );
    expect(createMock).not.toHaveBeenCalled();
  });
});
