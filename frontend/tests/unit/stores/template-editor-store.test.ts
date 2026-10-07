import { beforeEach, describe, expect, it } from "vitest";

import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

interface ExtendedStore {
  duplicatePlacement: (key: string) => void;
  undo: () => void;
  redo: () => void;
  bringToFront: (key: string) => void;
  sendToBack: (key: string) => void;
}

const extended = () =>
  useTemplateEditorStore.getState() as unknown as ExtendedStore;

const placement = (key: string, z: number) => ({
  key,
  kind: "field" as const,
  page: 1,
  x_ratio: 0.1,
  y_ratio: 0.4,
  w_ratio: 0.3,
  h_ratio: 0.05,
  z_index: z,
  field_definition_id: "f1",
});

const imagePlacement = (key: string, z: number) => ({
  key,
  kind: "image" as const,
  page: 1,
  x_ratio: 0.1,
  y_ratio: 0.4,
  w_ratio: 0.3,
  h_ratio: 0.05,
  z_index: z,
  asset_id: "a1",
});

beforeEach(() => {
  useTemplateEditorStore.getState().reset();
});

describe("template-editor-store (herramientas R3)", () => {
  it("duplica un placement con offset +0.02", () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [imagePlacement("k1", 0)],
    });

    extended().duplicatePlacement("k1");

    const placements = useTemplateEditorStore.getState().placements;
    expect(placements).toHaveLength(2);
    const copy = placements[1];
    expect(copy.x_ratio).toBeCloseTo(0.12, 5);
    expect(copy.y_ratio).toBeCloseTo(0.42, 5);
  });

  it("no duplica un FieldPlacement (INV-09)", () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [placement("k1", 0)],
    });

    extended().duplicatePlacement("k1");

    expect(useTemplateEditorStore.getState().placements).toHaveLength(1);
  });

  it("hace undo y redo de los cambios", () => {
    useTemplateEditorStore.getState().addPlacement(placement("k2", 0));
    expect(useTemplateEditorStore.getState().placements).toHaveLength(1);

    extended().undo();
    expect(useTemplateEditorStore.getState().placements).toHaveLength(0);

    extended().redo();
    expect(useTemplateEditorStore.getState().placements).toHaveLength(1);
  });

  it("trae al frente con z_index = max + 1", () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [placement("k1", 0), placement("k2", 5)],
    });

    extended().bringToFront("k1");

    const updated = useTemplateEditorStore
      .getState()
      .placements.find((p) => p.key === "k1");
    expect(updated?.z_index).toBe(6);
  });

  it("envía al fondo con z_index = min - 1", () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [placement("k1", 2), placement("k2", 5)],
    });

    extended().sendToBack("k2");

    const updated = useTemplateEditorStore
      .getState()
      .placements.find((p) => p.key === "k2");
    expect(updated?.z_index).toBe(1);
  });
});
