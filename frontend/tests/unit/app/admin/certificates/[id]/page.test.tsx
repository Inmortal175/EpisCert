import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("next/navigation", () => ({
  useParams: () => ({ id: "abc" }),
}));

vi.mock("@/lib/api/resources", () => ({
  retrieveCertificate: vi.fn(),
  revokeCertificate: vi.fn(),
  fetchCertificatePdf: vi.fn(),
  certificateDownloadUrl: (id: string) => `/api/v1/certificates/${id}/download`,
}));

import CertificateDetailPage from "@/app/admin/certificates/[id]/page";
import { retrieveCertificate } from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const retrieveMock = retrieveCertificate as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("CertificateDetailPage", () => {
  it("muestra descarga y revocar para un certificado emitido", async () => {
    retrieveMock.mockResolvedValue({
      id: "abc",
      certificate_type_id: "c1",
      template_version_id: "v1",
      issued_at: "2026-01-01T00:00:00Z",
      expires_at: null,
      status: "issued",
      token: "token-abc",
      pdf_sha256: "a".repeat(64),
    });

    renderWithIntl(<CertificateDetailPage />);

    expect(await screen.findByText("Descargar PDF")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Revocar" }),
    ).toBeInTheDocument();
  });
});
