import { fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api-client", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("@/lib/api-client")>();
  return { ...actual, apiClient: { GET: vi.fn() } };
});

vi.mock("@/components/ui/pdf-viewer-dialog", () => ({
  PdfViewerDialog: ({ open }: { open: boolean }) =>
    open ? <div data-testid="pdf-dialog" /> : null,
}));

import { TokenVerification } from "@/components/public/token-verification";
import { ApiError, apiClient } from "@/lib/api-client";
import { renderWithIntl } from "@/tests/unit/test-utils";

const getMock = apiClient.GET as unknown as Mock;

const DOWNLOAD_PATH = "/public/certificates/{token}/download";

const issuedResult = {
  certificate_type_name: "Curso Python",
  issued_at: "2026-01-01T12:00:00Z",
  status: "issued",
  revoked_at: null,
  revocation_reason: null,
};

function mockIssued(): void {
  getMock.mockImplementation((path: string) =>
    path === DOWNLOAD_PATH
      ? Promise.resolve({ data: new ArrayBuffer(4) })
      : Promise.resolve({ data: issuedResult }),
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("TokenVerification", () => {
  it("muestra los datos del certificado verificado", async () => {
    getMock.mockResolvedValue({ data: issuedResult });

    renderWithIntl(<TokenVerification token="tok-1" />);

    await screen.findByText("Curso Python");
    expect(screen.getAllByText("Emitido").length).toBeGreaterThan(0);
  });

  it("muestra el motivo cuando el certificado está revocado", async () => {
    getMock.mockResolvedValue({
      data: {
        certificate_type_name: "Curso Python",
        issued_at: "2026-01-01T12:00:00Z",
        status: "revoked",
        revoked_at: "2026-02-01T12:00:00Z",
        revocation_reason: "Datos incorrectos",
      },
    });

    renderWithIntl(<TokenVerification token="tok-2" />);

    await screen.findByText("Revocado");
    expect(screen.getByText("Datos incorrectos")).toBeInTheDocument();
  });

  it("traduce el 404 a un mensaje de no encontrado", async () => {
    getMock.mockRejectedValue(new ApiError(404, null));

    renderWithIntl(<TokenVerification token="nope" />);

    await waitFor(() =>
      expect(
        screen.getByText("No se encontró un certificado con este código."),
      ).toBeInTheDocument(),
    );
  });

  it("ofrece ver y descargar el certificado cuando es válido", async () => {
    getMock.mockResolvedValue({ data: issuedResult });

    renderWithIntl(<TokenVerification token="tok-1" />);

    await screen.findByText("Curso Python");
    expect(
      screen.getByRole("button", { name: /Ver certificado/ }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Descargar certificado/ }),
    ).toBeInTheDocument();
  });

  it("abre el visor al ver el certificado", async () => {
    mockIssued();

    renderWithIntl(<TokenVerification token="tok-1" />);
    await screen.findByText("Curso Python");

    fireEvent.click(screen.getByRole("button", { name: /Ver certificado/ }));

    expect(await screen.findByTestId("pdf-dialog")).toBeInTheDocument();
    expect(getMock).toHaveBeenCalledWith(
      DOWNLOAD_PATH,
      expect.objectContaining({ params: { path: { token: "tok-1" } } }),
    );
  });

  it("descarga el certificado al pulsar Descargar", async () => {
    mockIssued();
    const createObjectURL = vi.fn(() => "blob:cert");
    const revokeObjectURL = vi.fn();
    vi.stubGlobal("URL", { createObjectURL, revokeObjectURL });
    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => undefined);

    renderWithIntl(<TokenVerification token="tok-1" />);
    await screen.findByText("Curso Python");

    fireEvent.click(
      screen.getByRole("button", { name: /Descargar certificado/ }),
    );

    await waitFor(() => expect(createObjectURL).toHaveBeenCalled());
    expect(clickSpy).toHaveBeenCalled();

    clickSpy.mockRestore();
  });
});

describe("TokenVerification: orden firmada (RN-26.21)", () => {
  const withOrder = (over: Record<string, unknown> = {}) => ({
    ...issuedResult,
    order: {
      code: "OE-2026-AB12",
      required_signatures: 2,
      signed: 2,
      proof_valid: true,
      signed_pdf_available: true,
      signers: [
        { name: "Ana Prueba", role: "Director", signed_at: "2026-01-01T10:00:00Z" },
        { name: "Luis Ríos", role: "Decano", signed_at: "2026-01-01T11:00:00Z" },
      ],
      ...over,
    },
  });

  it("muestra el código, los firmantes con su cargo y la prueba válida", async () => {
    getMock.mockResolvedValue({ data: withOrder() });
    renderWithIntl(<TokenVerification token="tok" />);

    expect(await screen.findByText("OE-2026-AB12")).toBeInTheDocument();
    expect(screen.getByText(/Ana Prueba/)).toBeInTheDocument();
    expect(screen.getByText(/Director/)).toBeInTheDocument();
    expect(screen.getByText(/Luis Ríos/)).toBeInTheDocument();
    expect(screen.getByText("2 de 2 firmas")).toBeInTheDocument();
    expect(screen.getByText("Pertenencia al lote verificada")).toBeInTheDocument();
  });

  it("enlaza al PDF firmado solo si está disponible", async () => {
    getMock.mockResolvedValue({ data: withOrder() });
    const { unmount } = renderWithIntl(<TokenVerification token="tok" />);
    const link = await screen.findByRole("link", { name: "Ver orden firmada (PDF)" });
    expect(link.getAttribute("href")).toMatch(/\/public\/certificates\/tok\/order$/);
    unmount();

    getMock.mockResolvedValue({ data: withOrder({ signed_pdf_available: false }) });
    renderWithIntl(<TokenVerification token="tok" />);
    await screen.findByText("OE-2026-AB12");
    expect(screen.queryByRole("link", { name: "Ver orden firmada (PDF)" })).not.toBeInTheDocument();
  });

  it("advierte cuando la prueba de pertenencia no es válida", async () => {
    getMock.mockResolvedValue({ data: withOrder({ proof_valid: false }) });
    renderWithIntl(<TokenVerification token="tok" />);
    expect(await screen.findByText("No se pudo verificar la pertenencia al lote")).toBeInTheDocument();
  });

  it("no muestra bloque de orden en certificados emitidos sin orden", async () => {
    getMock.mockResolvedValue({ data: { ...issuedResult, order: null } });
    renderWithIntl(<TokenVerification token="tok" />);
    await screen.findByText("Curso Python");
    expect(screen.queryByText(/Orden de emisión/)).not.toBeInTheDocument();
  });
});
