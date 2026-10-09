import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listAssets: vi.fn(),
  uploadAsset: vi.fn(),
  ensureQrAsset: vi.fn(),
  assetContentUrl: (id: string) => `/api/v1/assets/${id}/content`,
}));

import { AssetPalette } from "@/components/admin/templates/editor/asset-palette";
import { ensureQrAsset, listAssets } from "@/lib/api/resources";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { renderWithIntl } from "@/tests/unit/test-utils";

const listMock = listAssets as unknown as Mock;
const qrMock = ensureQrAsset as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  useTemplateEditorStore.getState().reset();
  listMock.mockResolvedValue([
    { id: "a1", kind: "signature", mime: "image/png", sha256: "0", url: "/x" },
    { id: "q1", kind: "qr", mime: "image/png", sha256: "0", url: "/x" },
  ]);
  qrMock.mockResolvedValue({
    id: "qr1",
    kind: "qr",
    mime: "image/png",
    sha256: "0",
    url: "/x",
  });
});

describe("AssetPalette", () => {
  it("lista los recursos disponibles", async () => {
    renderWithIntl(<AssetPalette />);
    expect(await screen.findByAltText("")).toBeInTheDocument();
    expect(screen.getAllByText("Firma").length).toBeGreaterThan(0);
  });

  it("no lista los assets QR (se agregan con el botón dedicado)", async () => {
    renderWithIntl(<AssetPalette />);
    expect(await screen.findByAltText("")).toBeInTheDocument();

    expect(screen.queryByText("QR")).not.toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Agregar QR" }),
    ).toBeInTheDocument();
  });

  it("agrega un image placement al pulsar Agregar", async () => {
    renderWithIntl(<AssetPalette />);
    fireEvent.click(await screen.findByRole("button", { name: "Agregar" }));

    await waitFor(() =>
      expect(useTemplateEditorStore.getState().placements).toHaveLength(1),
    );
    const placement = useTemplateEditorStore.getState().placements[0];
    expect(placement.kind).toBe("image");
    expect(placement.asset_id).toBe("a1");
  });

  it("agrega el placement QR con el asset singleton", async () => {
    renderWithIntl(<AssetPalette />);
    fireEvent.click(await screen.findByRole("button", { name: "Agregar QR" }));

    await waitFor(() => expect(qrMock).toHaveBeenCalled());
    await waitFor(() =>
      expect(useTemplateEditorStore.getState().placements).toHaveLength(1),
    );
    expect(useTemplateEditorStore.getState().placements[0].asset_id).toBe("qr1");
  });

  it("no duplica el QR si ya está colocado y lo vuelve a seleccionar", async () => {
    renderWithIntl(<AssetPalette />);
    const button = await screen.findByRole("button", { name: "Agregar QR" });
    fireEvent.click(button);
    await waitFor(() =>
      expect(useTemplateEditorStore.getState().placements).toHaveLength(1),
    );
    const firstKey = useTemplateEditorStore.getState().placements[0].key;

    act(() => {
      useTemplateEditorStore.getState().selectNone();
    });
    fireEvent.click(button);

    await waitFor(() => expect(qrMock).toHaveBeenCalledTimes(2));
    expect(useTemplateEditorStore.getState().placements).toHaveLength(1);
    expect(useTemplateEditorStore.getState().selectedKeys).toEqual([firstKey]);
  });
});
