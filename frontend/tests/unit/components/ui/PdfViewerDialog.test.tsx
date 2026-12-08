import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const pdfjsMock = vi.hoisted(() => ({ GlobalWorkerOptions: { workerSrc: "" } }));

vi.mock("pdfjs-dist", () => ({
  GlobalWorkerOptions: pdfjsMock.GlobalWorkerOptions,
  getDocument: vi.fn((params: { data: ArrayBuffer | Uint8Array }) => {
    // Simula la transferencia al worker (pdfjs detacha el buffer recibido).
    const view =
      params.data instanceof Uint8Array
        ? params.data
        : new Uint8Array(params.data);
    try {
      structuredClone(view, { transfer: [view.buffer] });
    } catch {
      // entornos sin structuredClone: no simula el detach
    }
    return {
      promise: Promise.resolve({
        numPages: 1,
        getPage: vi.fn().mockResolvedValue({
          getViewport: ({ scale }: { scale: number }) => ({
            width: 100 * scale,
            height: 200 * scale,
          }),
          render: () => ({ promise: Promise.resolve() }),
        }),
      }),
    };
  }),
}));

import { PdfViewerDialog } from "@/components/ui/pdf-viewer-dialog";
import { renderWithIntl } from "@/tests/unit/test-utils";

beforeEach(() => {
  vi.clearAllMocks();
});

describe("PdfViewerDialog", () => {
  it("renderiza un modal con el PDF", async () => {
    renderWithIntl(
      <PdfViewerDialog
        open
        onOpenChange={vi.fn()}
        src={new ArrayBuffer(0)}
      />,
    );

    expect(await screen.findByRole("dialog")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getByTestId("pdf-viewer-canvas")).toBeInTheDocument(),
    );
  });

  it("carga el worker de pdfjs bajo el base path (T-240)", async () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "/cert/api/v1");
    pdfjsMock.GlobalWorkerOptions.workerSrc = "";
    renderWithIntl(
      <PdfViewerDialog open onOpenChange={vi.fn()} src={new ArrayBuffer(0)} />,
    );

    await waitFor(() =>
      expect(pdfjsMock.GlobalWorkerOptions.workerSrc).toBe(
        "/cert/pdf.worker.min.mjs",
      ),
    );
    vi.unstubAllEnvs();
  });

  it("se cierra con Escape", async () => {
    const onOpenChange = vi.fn();
    renderWithIntl(
      <PdfViewerDialog
        open
        onOpenChange={onOpenChange}
        src={new ArrayBuffer(0)}
      />,
    );

    fireEvent.keyDown(document, { key: "Escape" });

    await waitFor(() => expect(onOpenChange).toHaveBeenCalledWith(false));
  });

  it("tiene controles de zoom", () => {
    renderWithIntl(
      <PdfViewerDialog
        open
        onOpenChange={vi.fn()}
        src={new ArrayBuffer(0)}
      />,
    );

    expect(screen.getByRole("button", { name: "Acercar" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Alejar" })).toBeInTheDocument();
  });

  it("conserva el buffer original (pdfjs no lo detacha)", async () => {
    const src = new ArrayBuffer(16);
    renderWithIntl(
      <PdfViewerDialog open onOpenChange={vi.fn()} src={src} />,
    );

    await screen.findByTestId("pdf-viewer-canvas");

    expect(src.byteLength).toBe(16);
  });
});
