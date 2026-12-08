import { screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

const pdfjsMock = vi.hoisted(() => ({ GlobalWorkerOptions: { workerSrc: "" } }));

vi.mock("react-konva", () => ({
  Stage: ({
    children,
    className,
  }: {
    children?: React.ReactNode;
    className?: string;
  }) => (
    <div data-testid="pdf-stage" className={className}>
      {children}
    </div>
  ),
  Layer: ({ children }: { children?: React.ReactNode }) => <div>{children}</div>,
  Image: () => <div data-testid="pdf-page" />,
}));

vi.mock("pdfjs-dist", () => ({
  GlobalWorkerOptions: pdfjsMock.GlobalWorkerOptions,
  getDocument: vi.fn(() => ({
    promise: Promise.resolve({
      getPage: vi.fn().mockResolvedValue({
        getViewport: ({ scale }: { scale: number }) => ({
          width: 100 * scale,
          height: 200 * scale,
        }),
        render: () => ({ promise: Promise.resolve() }),
      }),
    }),
  })),
}));

vi.mock("@/lib/api/resources", () => ({
  fetchTemplateVersionPdf: vi.fn(),
}));

import { PdfCanvas } from "@/components/admin/templates/editor/pdf-canvas";
import { fetchTemplateVersionPdf } from "@/lib/api/resources";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { renderWithIntl } from "@/tests/unit/test-utils";

const fetchMock = fetchTemplateVersionPdf as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  pdfjsMock.GlobalWorkerOptions.workerSrc = "";
  useTemplateEditorStore.getState().reset();
});

describe("PdfCanvas", () => {
  it("muestra loading y luego el lienzo renderizado", async () => {
    fetchMock.mockResolvedValue(new ArrayBuffer(0));

    renderWithIntl(<PdfCanvas templateVersionId="v1" />);

    expect(screen.getByRole("status")).toBeInTheDocument();
    expect(await screen.findByTestId("pdf-stage")).toBeInTheDocument();
  });

  it("muestra error y permite reintentar", async () => {
    fetchMock.mockRejectedValue(new Error("boom"));

    renderWithIntl(<PdfCanvas templateVersionId="v1" />);

    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Reintentar" }),
    ).toBeInTheDocument();
  });

  it("configura el worker de pdfjs", async () => {
    fetchMock.mockResolvedValue(new ArrayBuffer(0));

    renderWithIntl(<PdfCanvas templateVersionId="v1" />);
    await screen.findByTestId("pdf-stage");

    await waitFor(() =>
      expect(pdfjsMock.GlobalWorkerOptions.workerSrc).toBe(
        "/pdf.worker.min.mjs",
      ),
    );
  });

  it("carga el worker de pdfjs bajo el base path (T-240)", async () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "/cert/api/v1");
    fetchMock.mockResolvedValue(new ArrayBuffer(0));

    renderWithIntl(<PdfCanvas templateVersionId="v1" />);
    await screen.findByTestId("pdf-stage");

    await waitFor(() =>
      expect(pdfjsMock.GlobalWorkerOptions.workerSrc).toBe(
        "/cert/pdf.worker.min.mjs",
      ),
    );
    vi.unstubAllEnvs();
  });

  it("aplica una sombra a la hoja (efecto tipo Canva)", async () => {
    fetchMock.mockResolvedValue(new ArrayBuffer(0));

    renderWithIntl(<PdfCanvas templateVersionId="v1" />);

    const stage = await screen.findByTestId("pdf-stage");
    expect(stage.className).toContain("shadow");
  });
});
