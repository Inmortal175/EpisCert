import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listCertificateTypes: vi.fn(),
  deactivateCertificateType: vi.fn(),
}));

import CertificateTypesPage from "@/app/admin/certificate-types/page";
import { ApiError } from "@/lib/api-client";
import { listCertificateTypes } from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const listMock = listCertificateTypes as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("CertificateTypesPage", () => {
  it("renderiza los tipos devueltos", async () => {
    listMock.mockResolvedValue({
      count: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
      results: [{ id: "1", code: "PY", name: "Python", active: true }],
    });

    renderWithIntl(<CertificateTypesPage />);

    expect(await screen.findByText("Python")).toBeInTheDocument();
    expect(screen.getByText("PY")).toBeInTheDocument();
  });

  it("muestra el estado vacío", async () => {
    listMock.mockResolvedValue({ results: [], count: 0, total_pages: 1 });

    renderWithIntl(<CertificateTypesPage />);

    expect(await screen.findByText("No hay resultados.")).toBeInTheDocument();
  });

  it("muestra el estado de error si falla la carga", async () => {
    listMock.mockRejectedValue(
      new ApiError(500, { type: "about:blank", title: "Error", status: 500 }),
    );

    renderWithIntl(<CertificateTypesPage />);

    expect(await screen.findByRole("alert")).toBeInTheDocument();
  });
});
