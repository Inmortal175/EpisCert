import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api-client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api-client")>();
  return { ...actual, apiClient: { GET: vi.fn() } };
});

vi.mock("@/components/ui/pdf-viewer-dialog", () => ({
  PdfViewerDialog: ({ open }: { open: boolean }) =>
    open ? <div data-testid="pdf-dialog" /> : null,
}));

vi.mock("@/lib/csv", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/csv")>();
  return { ...actual, downloadCsv: vi.fn() };
});

import { HomeSearch } from "@/components/public/home-search";
import { ApiError, apiClient } from "@/lib/api-client";
import { downloadCsv } from "@/lib/csv";
import { renderWithIntl } from "@/tests/unit/test-utils";

const getMock = apiClient.GET as unknown as Mock;
const downloadMock = downloadCsv as unknown as Mock;
const DOWNLOAD_PATH = "/public/certificates/{token}/download";

type Summary = {
  certificate_type_name: string;
  certificate_code: string;
  issued_at: string;
  status: "issued" | "revoked";
  token: string;
};

const summary: Summary = {
  certificate_type_name: "Curso Python",
  certificate_code: "CERT-tok-9",
  issued_at: "2026-01-01T00:00:00Z",
  status: "issued",
  token: "tok-9",
};

function mockSearch(certificates: Summary[] = [summary]) {
  getMock.mockImplementation((path: string) =>
    path === DOWNLOAD_PATH
      ? Promise.resolve({ data: new ArrayBuffer(4) })
      : Promise.resolve({ data: { certificates } }),
  );
}

function searchDni(dni = "12345678") {
  fireEvent.change(screen.getByLabelText("DNI"), { target: { value: dni } });
  fireEvent.submit(screen.getByLabelText("DNI").closest("form")!);
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("HomeSearch", () => {
  it("muestra una tabla con la información del certificado", async () => {
    mockSearch();
    renderWithIntl(<HomeSearch />);

    searchDni();

    await screen.findAllByText("Curso Python");
    expect(
      screen.getByRole("columnheader", { name: /Certificado/ }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("columnheader", { name: /Código/ }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("columnheader", { name: /Estado/ }),
    ).toBeInTheDocument();
    expect(screen.getAllByText("CERT-tok-9").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Vigente").length).toBeGreaterThan(0);
  });

  it("ofrece ver y descargar cada certificado", async () => {
    mockSearch();
    renderWithIntl(<HomeSearch />);

    searchDni();

    await screen.findAllByText("Curso Python");
    expect(screen.getAllByRole("button", { name: "Ver" }).length).toBeGreaterThan(0);
    expect(
      screen.getAllByRole("button", { name: "Descargar" }).length,
    ).toBeGreaterThan(0);
  });

  it("abre el visor del certificado al pulsar Ver", async () => {
    mockSearch();
    renderWithIntl(<HomeSearch />);

    searchDni();
    await screen.findAllByText("Curso Python");

    fireEvent.click(screen.getAllByRole("button", { name: "Ver" })[0]);

    expect(await screen.findByTestId("pdf-dialog")).toBeInTheDocument();
    expect(getMock).toHaveBeenCalledWith(
      DOWNLOAD_PATH,
      expect.objectContaining({ params: { path: { token: "tok-9" } } }),
    );
  });

  it("muestra un mensaje cuando no hay resultados", async () => {
    mockSearch([]);
    renderWithIntl(<HomeSearch />);

    searchDni("00000000");

    expect(
      await screen.findByText(/No se encontraron certificados/),
    ).toBeInTheDocument();
  });

  it("muestra un error para DNI inválido", async () => {
    getMock.mockRejectedValue(new ApiError(400, null));
    renderWithIntl(<HomeSearch />);

    searchDni("abc");

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent("DNI"),
    );
  });

  it("muestra el estado revocado con su etiqueta", async () => {
    mockSearch([{ ...summary, status: "revoked", token: "tok-r" }]);
    renderWithIntl(<HomeSearch />);

    searchDni();

    await screen.findAllByText("Curso Python");
    expect(screen.getAllByText("Revocado").length).toBeGreaterThan(0);
  });

  it("filtra los resultados por estado", async () => {
    mockSearch([
      summary,
      { ...summary, status: "revoked", token: "tok-r", certificate_code: "CERT-r" },
    ]);
    renderWithIntl(<HomeSearch />);
    searchDni();

    await screen.findAllByText("Curso Python");
    fireEvent.change(screen.getByLabelText("Estado"), {
      target: { value: "revoked" },
    });

    const table = screen.getByRole("table");
    await waitFor(() => expect(within(table).queryByText("Vigente")).toBeNull());
    expect(within(table).getAllByText("Revocado").length).toBe(1);
  });

  it("filtra los resultados por tipo", async () => {
    mockSearch([
      summary,
      { ...summary, token: "tok-j", certificate_type_name: "Curso Java" },
    ]);
    renderWithIntl(<HomeSearch />);
    searchDni();

    await screen.findAllByText("Curso Python");
    fireEvent.change(screen.getByLabelText("Tipo"), {
      target: { value: "Curso Java" },
    });

    const table = screen.getByRole("table");
    await waitFor(() =>
      expect(within(table).queryByText("Curso Python")).toBeNull(),
    );
    expect(within(table).getByText("Curso Java")).toBeInTheDocument();
  });

  it("exporta los resultados filtrados a CSV", async () => {
    mockSearch([summary]);
    renderWithIntl(<HomeSearch />);
    searchDni();

    await screen.findAllByText("Curso Python");
    fireEvent.click(screen.getByRole("button", { name: /Exportar CSV/ }));

    expect(downloadMock).toHaveBeenCalledTimes(1);
    const [filename, content] = downloadMock.mock.calls[0];
    expect(filename).toContain("12345678");
    expect(content).toContain("Curso Python");
    expect(content).toContain("CERT-tok-9");
  });

  it("pagina los resultados con 5 por defecto y permite cambiar el tamaño", async () => {
    const many = Array.from({ length: 7 }, (_, index) => ({
      ...summary,
      token: `tok-${index}`,
      certificate_code: `C-${index}`,
    }));
    mockSearch(many);
    renderWithIntl(<HomeSearch />);
    searchDni();

    await screen.findAllByText("Curso Python");
    const table = screen.getByRole("table");
    // 5 por página (default): encabezado + 5 filas
    expect(within(table).getAllByRole("row")).toHaveLength(6);
    expect(screen.getByText("Página 1 de 2")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Filas por página"), {
      target: { value: "10" },
    });

    await waitFor(() =>
      expect(within(table).getAllByRole("row")).toHaveLength(8),
    );
    expect(screen.getByText("Página 1 de 1")).toBeInTheDocument();
  });
});
