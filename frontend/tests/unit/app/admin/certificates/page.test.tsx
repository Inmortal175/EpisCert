import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listCertificates: vi.fn(),
}));

import CertificatesPage from "@/app/admin/certificates/page";
import { listCertificates } from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const listMock = listCertificates as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("CertificatesPage", () => {
  it("lista los certificados", async () => {
    listMock.mockResolvedValue({
      results: [
        {
          id: "c1",
          certificate_type_id: "ct1",
          certificate_type_name: "Curso Python",
          certificate_code: "CERT-1",
          full_name: "Ana Pérez",
          issued_at: "2026-01-01T00:00:00Z",
          status: "issued",
          token: "tok",
        },
      ],
      total_pages: 1,
    });

    renderWithIntl(<CertificatesPage />);

    expect(await screen.findByText("Ana Pérez")).toBeInTheDocument();
    expect(screen.getByText("Curso Python")).toBeInTheDocument();
    expect(screen.getByText("CERT-1")).toBeInTheDocument();
    expect((await screen.findAllByText("Emitido")).length).toBeGreaterThan(0);
  });
});
