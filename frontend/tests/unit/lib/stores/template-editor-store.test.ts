import { beforeEach, describe, expect, it } from "vitest";

import {
  useTemplateEditorStore,
  type EditorPlacement,
} from "@/lib/stores/template-editor-store";

function placement(
  overrides: Partial<Omit<EditorPlacement, "key">> = {},
): Omit<EditorPlacement, "key"> {
  return {
    kind: "field",
    page: 1,
    x_ratio: 0.1,
    y_ratio: 0.2,
    w_ratio: 0.4,
    h_ratio: 0.05,
    z_index: 0,
    field_definition_id: "f1",
    ...overrides,
  };
}

beforeEach(() => {
  useTemplateEditorStore.getState().reset();
});

describe("template-editor-store", () => {
  it("initialize carga placements y deja dirty=false", () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [{ key: "k1", ...placement() }],
    });

    const state = useTemplateEditorStore.getState();
    expect(state.templateVersionId).toBe("v1");
    expect(state.placements).toHaveLength(1);
    expect(state.dirty).toBe(false);
  });

  it("addPlacement agrega, selecciona y marca dirty", () => {
    const key = useTemplateEditorStore.getState().addPlacement(placement());

    const state = useTemplateEditorStore.getState();
    expect(state.placements).toHaveLength(1);
    expect(state.placements[0].key).toBe(key);
    expect(state.selectedId).toBe(key);
    expect(state.dirty).toBe(true);
  });

  it("updatePlacement aplica el patch y marca dirty", () => {
    const key = useTemplateEditorStore.getState().addPlacement(placement());
    useTemplateEditorStore.getState().markSaved();

    useTemplateEditorStore.getState().updatePlacement(key, { x_ratio: 0.5 });

    const state = useTemplateEditorStore.getState();
    expect(state.placements[0].x_ratio).toBe(0.5);
    expect(state.dirty).toBe(true);
  });

  it("removePlacement elimina y limpia la selección", () => {
    const key = useTemplateEditorStore.getState().addPlacement(placement());

    useTemplateEditorStore.getState().removePlacement(key);

    const state = useTemplateEditorStore.getState();
    expect(state.placements).toHaveLength(0);
    expect(state.selectedId).toBeNull();
    expect(state.dirty).toBe(true);
  });

  it("markSaved limpia dirty y copia originales", () => {
    useTemplateEditorStore.getState().addPlacement(placement());

    useTemplateEditorStore.getState().markSaved();

    const state = useTemplateEditorStore.getState();
    expect(state.dirty).toBe(false);
    expect(state.originalPlacements).toHaveLength(1);
  });

  it("setZoom y setPage no marcan dirty", () => {
    useTemplateEditorStore.getState().setZoom(2);
    useTemplateEditorStore.getState().setPage(3);

    const state = useTemplateEditorStore.getState();
    expect(state.zoom).toBe(2);
    expect(state.page).toBe(3);
    expect(state.dirty).toBe(false);
  });
});

describe("template-editor-store: QR", () => {
  it("duplicatePlacement no duplica el QR (uno por versión)", () => {
    const store = useTemplateEditorStore.getState();
    store.initialize({
      templateVersionId: "v1",
      placements: [
        {
          key: "q",
          kind: "qr",
          page: 1,
          x_ratio: 0.7,
          y_ratio: 0.7,
          w_ratio: 0.1,
          h_ratio: 0.07,
          z_index: 0,
          asset_id: "qr1",
        },
      ],
    });
    useTemplateEditorStore.getState().duplicatePlacement("q");
    expect(useTemplateEditorStore.getState().placements).toHaveLength(1);
  });
});
